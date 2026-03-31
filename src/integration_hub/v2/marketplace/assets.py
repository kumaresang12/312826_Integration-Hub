"""Fetch agents, tools, and models for the Extensions UI.

Agents come from the Hub in-memory registry. Tools are listed from the
LiteLLM MCP gateway. Models are listed from LiteLLM's model API.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from integration_hub.v2.agents.registry import get_all_agents

_log = logging.getLogger(__name__)

_LITELLM_MODELS_PATH = "/v1/models"
_MCP_GATEWAY_SUFFIX = "/mcp"


def _gateway_headers(api_key: str | None) -> dict[str, str] | None:
    if not api_key:
        return None
    return {"Authorization": f"Bearer {api_key}"}


def _normalise_agent_from_card(agent: Any) -> dict[str, Any]:
    """Map an in-memory ``AgentCard`` to the Extensions UI shape."""
    return {
        "id": agent.name,
        "name": agent.name,
        "description": agent.description,
        "stages": list(agent.stages),
    }


def _normalise_agent(raw: dict[str, Any]) -> dict[str, Any]:
    """Map a raw litellm agent record to the Extensions UI shape."""
    card = raw.get("agent_card_params") or {}
    meta = raw.get("metadata") or {}

    name = card.get("name") or raw.get("agent_name") or raw.get("name", "")
    agent_id = raw.get("agent_name") or raw.get("name") or name

    return {
        "id": agent_id,
        "name": name,
        "description": card.get("description") or raw.get("description", ""),
        "stages": meta.get("stages", []),
    }


async def fetch_marketplace_assets(
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Return normalised agents and tools for the Extensions UI.

    Args:
        litellm_base: LiteLLM proxy base URL.
        litellm_api_key: Optional master key for MCP gateway auth.

    Returns:
        ``{"agents": [...], "tools": [...]}`` with each entry shaped for
        the Canvas Extensions webview.
    """
    agents = [_normalise_agent_from_card(a) for a in get_all_agents()]
    tools = await _fetch_tools(litellm_base, litellm_api_key)
    return {"agents": agents, "tools": tools}


async def _fetch_tools(
    litellm_base: str,
    litellm_api_key: str | None,
) -> list[dict[str, Any]]:
    """Discover tools from the LiteLLM REST API endpoint."""
    # Use REST API instead of MCP gateway (which returns 500 errors)
    url = f"{litellm_base.rstrip('/')}/v1/mcp/tools"
    headers: dict[str, str] = {}
    if litellm_api_key:
        headers["x-litellm-api-key"] = litellm_api_key
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=headers, timeout=30.0)
            resp.raise_for_status()
            data = resp.json()
            
            # Response format: {"tools": [...]}
            tools_list = data.get("tools", []) if isinstance(data, dict) else []
            
            if not isinstance(tools_list, list):
                return []
            
            return [
                {
                    "id": t.get("name", ""),
                    "name": t.get("name", ""),
                    "description": t.get("description", ""),
                    "server": t.get("name", "").split("_-_")[0] if "_-_" in t.get("name", "") else "",
                }
                for t in tools_list
                if isinstance(t, dict)
            ]
    except Exception:
        _log.exception("Failed to fetch tools from REST API at %s", url)
        return []


async def fetch_marketplace_models(
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> list[dict[str, Any]]:
    """Return normalised models from LiteLLM.

    Each entry contains ``id`` (model_name used in API calls) and ``name``
    (human-friendly label) so Canvas can populate the model switcher.
    """
    url = f"{litellm_base.rstrip('/')}{_LITELLM_MODELS_PATH}"
    headers: dict[str, str] = {}
    if litellm_api_key:
        headers["Authorization"] = f"Bearer {litellm_api_key}"

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, headers=headers or None, timeout=30.0)
        except httpx.HTTPError:
            _log.exception("Failed to fetch models from LiteLLM")
            return []

    if resp.status_code >= 400:
        _log.error(
            "LiteLLM models query failed: %d %s",
            resp.status_code,
            resp.text[:200],
        )
        return []

    raw = resp.json()
    items: list[dict[str, Any]]
    if isinstance(raw, dict):
        items = raw.get("data", []) if isinstance(raw.get("data"), list) else []
    elif isinstance(raw, list):
        items = raw
    else:
        items = []

    return [_normalise_model(m) for m in items if isinstance(m, dict)]


def _normalise_model(raw: dict[str, Any]) -> dict[str, Any]:
    """Map a raw model record to the Canvas model switcher shape."""
    model_name = raw.get("model_name") or raw.get("id", "")
    model_info = raw.get("model_info") if isinstance(raw.get("model_info"), dict) else {}
    display = model_info.get("display_name") if model_info else None
    return {
        "id": model_name,
        "name": (display if isinstance(display, str) and display else "")
        or _humanise_model_name(str(model_name)),
    }


def _humanise_model_name(model_name: str) -> str:
    """Turn a model identifier like ``claude-sonnet-4-20250514`` into a readable label."""
    return model_name.replace("-", " ").replace("_", " ").title()
