"""MCP server exposing marketplace discovery tools via streamable HTTP.

Provides ``list_agents``, ``search_agents``, ``list_tools``, and
``search_tools`` so that agents can discover what is registered at
runtime.  Mounted at ``/v2/_mcp`` and registered on litellm's MCP registry.
"""

from __future__ import annotations

import json
import logging

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.server.fastmcp import FastMCP

from integration_hub.v2.skills import MARKETPLACE_SKILLS

_log = logging.getLogger(__name__)

HUB_MCP_SERVER_NAME = "integration_hub"


def _is_hub_gateway_tool(tool_name: str) -> bool:
    """Return True if ``tool_name`` was prefixed by the LiteLLM gateway for the Hub's own MCP server."""
    return tool_name.startswith(f"{HUB_MCP_SERVER_NAME}-")


async def _fetch_agents(
    litellm_base: str,
    auth_header: str | None,
) -> list[dict[str, object]]:
    """Fetch all agents from litellm's management API."""
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if auth_header:
        headers["Authorization"] = auth_header

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                f"{litellm_base}/v1/agents",
                headers=headers,
                timeout=30.0,
            )
        except httpx.HTTPError:
            _log.exception("Failed to fetch agents from litellm")
            return []

    if resp.status_code >= 400:
        _log.error("litellm agents query failed: %d %s", resp.status_code, resp.text[:200])
        return []

    data = resp.json()
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "data" in data:
        return data["data"] if isinstance(data["data"], list) else []
    return []


async def _fetch_tools(
    litellm_base: str, auth_header: str | None = None
) -> list[dict[str, object]]:
    """Discover tools from litellm's MCP gateway."""
    gateway_url = f"{litellm_base}/mcp/"
    headers: dict[str, str] | None = None
    if auth_header:
        headers = {"Authorization": auth_header}
    try:
        async with (
            httpx.AsyncClient(headers=headers, timeout=60.0) as _http_client,
            streamable_http_client(gateway_url, http_client=_http_client) as (read_stream, write_stream, _),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            result = await session.list_tools()
            return [
                {
                    "name": t.name,
                    "description": t.description or "",
                    **({"meta": dict(t.meta)} if hasattr(t, "meta") and t.meta else {}),
                }
                for t in result.tools
            ]
    except Exception:
        _log.exception("Failed to fetch tools from MCP gateway at %s", gateway_url)
        return []


async def _fetch_server_names(litellm_base: str, auth_header: str | None = None) -> set[str]:
    """Return the set of MCP server names registered on litellm."""
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if auth_header:
        headers["Authorization"] = auth_header
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{litellm_base}/v1/mcp/server",
                headers=headers,
                timeout=10.0,
            )
        if resp.status_code >= 400:
            return set()
        data = resp.json()
        if isinstance(data, list):
            return {
                str(s["server_name"]) for s in data if isinstance(s, dict) and "server_name" in s
            }
    except httpx.HTTPError:
        _log.exception("Failed to fetch MCP server list from litellm")
    return set()


def _strip_gateway_prefix(tool_name: str, server_names: set[str]) -> str:
    for name in server_names:
        sanitized = name.replace("-", "_")
        prefix = f"{sanitized}-"
        if tool_name.startswith(prefix):
            return tool_name[len(prefix) :]
    return tool_name


async def fetch_gateway_tool_names(litellm_base: str, auth_header: str | None = None) -> list[str]:
    """Return sorted, deduplicated, unprefixed tool names from the litellm MCP gateway."""
    tools = await _fetch_tools(litellm_base, auth_header)
    servers = await _fetch_server_names(litellm_base, auth_header)
    unique = {_strip_gateway_prefix(str(t.get("name", "")), servers) for t in tools}
    return sorted(unique)


def _matches(text: str, query: str) -> bool:
    lower_text = text.lower()
    return any(word in lower_text for word in query.lower().split())


def create_marketplace_mcp_server(
    litellm_base: str,
    *,
    litellm_master_key: str | None = None,
) -> FastMCP:
    """Build a ``FastMCP`` server with marketplace discovery tools."""
    auth_header = f"Bearer {litellm_master_key}" if litellm_master_key else None
    mcp = FastMCP("Asset Marketplace", stateless_http=True, streamable_http_path="/")

    _AGENT_DISCOVERY_INSTRUCTION = (
        "Use list_agents and search_agents to discover registered agents before mapping "
        "them to journey nodes or creating new ones."
    )

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _AGENT_DISCOVERY_INSTRUCTION},
    )
    async def list_agents() -> str:
        """List all agents registered on the marketplace."""
        agents = await _fetch_agents(litellm_base, auth_header)
        if not agents:
            return "No agents are currently registered on the marketplace."
        return json.dumps(agents, indent=2)

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _AGENT_DISCOVERY_INSTRUCTION},
    )
    async def search_agents(query: str, stage: str | None = None) -> str:
        """Search registered agents by name or description, optionally filtered by workflow stage.

        Args:
            query: Free-text query matched against agent name and description.
            stage: Optional workflow stage filter (e.g. THINKING, PLAN_READY, APPROVED, COMPLETE).
        """
        agents = await _fetch_agents(litellm_base, auth_header)
        if not agents:
            return (
                f"No agents found matching '{query}'. No agents are registered on the marketplace."
            )

        results = []
        for agent in agents:
            name = str(agent.get("agent_name", agent.get("name", "")))
            card = agent.get("agent_card_params", {})
            desc = str(card.get("description", "")) if isinstance(card, dict) else ""
            metadata = agent.get("metadata", {})
            stages = metadata.get("stages", []) if isinstance(metadata, dict) else []

            if stage and stage.upper() not in [s.upper() for s in stages if isinstance(s, str)]:
                continue
            if not _matches(name, query) and not _matches(desc, query):
                continue
            results.append(agent)

        if not results:
            agent_names = [str(a.get("agent_name", a.get("name", "unknown"))) for a in agents]
            stage_hint = f" for stage '{stage}'" if stage else ""
            return (
                f"No agents found matching '{query}'{stage_hint}. "
                f"Registered agents: {', '.join(agent_names)}"
            )
        return json.dumps(results, indent=2)

    _TOOL_DISCOVERY_INSTRUCTION = (
        "Use list_tools and search_tools to discover available MCP tools before mapping "
        "them to journey step nodes."
    )

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _TOOL_DISCOVERY_INSTRUCTION},
    )
    async def list_tools() -> str:
        """List all MCP tools available through the marketplace gateway."""
        tools = await _fetch_tools(litellm_base, auth_header)
        external = [t for t in tools if not _is_hub_gateway_tool(str(t.get("name", "")))]
        return json.dumps(external, indent=2)

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _TOOL_DISCOVERY_INSTRUCTION},
    )
    async def search_tools(query: str) -> str:
        """Search available MCP tools by name or description.

        Args:
            query: Free-text query matched against tool name and description.
        """
        tools = await _fetch_tools(litellm_base, auth_header)
        results = [
            t
            for t in tools
            if not _is_hub_gateway_tool(str(t.get("name", "")))
            and (
                _matches(str(t.get("name", "")), query)
                or _matches(str(t.get("description", "")), query)
            )
        ]
        return json.dumps(results, indent=2)

    @mcp.resource("skills://asset-marketplace")
    def get_skills() -> str:
        """Agent skills describing how to use marketplace discovery tools."""
        return json.dumps(MARKETPLACE_SKILLS)

    return mcp
