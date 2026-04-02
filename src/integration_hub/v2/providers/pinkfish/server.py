"""Pinkfish MCP proxy server.

Acts as a local FastMCP server that aggregates tools from all configured
Pinkfish MCP servers, handling JWT token exchange internally.  Mounted
at ``/_pinkfish_mcp`` in the hub app and registered on LiteLLM's MCP
registry so that tools appear in the canvas agent flow as
``mcp__pinkfish__<server>__<tool>``.

Auth flow
---------
1. POST ``/auth/token`` with ``X-Api-Key`` + ``X-Selected-Org`` → JWT (60 min TTL)
2. All MCP calls use ``Authorization: Bearer <jwt>`` + ``X-Selected-Org``
3. Application servers (Salesforce, Excel) also need ``X-PinkConnect-Connection-Id``

Tool naming
-----------
Each Pinkfish tool is prefixed with the server name to avoid collisions:
  ``web_search__search_googlesearch``, ``salesforce__get_accounts``, etc.

Configuration (env vars)
------------------------
PINKFISH_API_URL          Base API URL (default: https://app-api.app.pinkfish.ai)
PINKFISH_MCP_URL          Base MCP URL (default: https://mcp.app.pinkfish.ai)
PINKFISH_API_KEY          Required — Pinkfish API key
PINKFISH_ORG_ID           Required — Pinkfish organisation ID
PINKFISH_SALESFORCE_PCID  PinkConnect connection ID for Salesforce
PINKFISH_EXCEL_PCID       PinkConnect connection ID for Microsoft Excel
PINKFISH_SERVERS          Comma-separated list of servers to aggregate
                          (default: web-search,web-scraping,pinkfish-sidekick,
                           salesforce,microsoft-excel)
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

_log = logging.getLogger(__name__)

# Load credentials from litellm_service/.env when not already set in the environment
# (covers local dev where the hub is started from the project root)
_LITELLM_ENV = (
    Path(__file__).parents[5]
    / "src"
    / "reinvention_ai_integration_hub"
    / "services"
    / "litellm_service"
    / ".env"
)
if _LITELLM_ENV.exists():
    load_dotenv(_LITELLM_ENV, override=False)

PINKFISH_API_URL: str = os.getenv("PINKFISH_API_URL", "https://app-api.app.pinkfish.ai")
PINKFISH_MCP_URL: str = os.getenv("PINKFISH_MCP_URL", "https://mcp.app.pinkfish.ai")
PINKFISH_API_KEY: str = os.getenv("PINKFISH_API_KEY", "")
PINKFISH_ORG_ID: str = os.getenv("PINKFISH_ORG_ID", "")

PINKFISH_MCP_SERVER_NAME = "pinkfish"

# Servers that need a PinkConnect connection ID (application integrations)
_PCID_MAP: dict[str, str] = {
    "salesforce": os.getenv("PINKFISH_SALESFORCE_PCID", ""),
    "microsoft-excel": os.getenv("PINKFISH_EXCEL_PCID", ""),
}

_DEFAULT_SERVERS = "web-search,web-scraping,pinkfish-sidekick,salesforce,microsoft-excel"
_SERVERS: list[str] = [
    s.strip()
    for s in os.getenv("PINKFISH_SERVERS", _DEFAULT_SERVERS).split(",")
    if s.strip()
]

# ---------------------------------------------------------------------------
# JWT token cache (shared across all requests)
# ---------------------------------------------------------------------------
_jwt_token: str = ""
_jwt_expiry: float = 0.0
_jwt_lock: asyncio.Lock | None = None


def _get_jwt_lock() -> asyncio.Lock:
    global _jwt_lock  # noqa: PLW0603
    if _jwt_lock is None:
        _jwt_lock = asyncio.Lock()
    return _jwt_lock


async def _get_jwt() -> str:
    """Return a valid Pinkfish JWT, refreshing 60 s before expiry."""
    global _jwt_token, _jwt_expiry  # noqa: PLW0603
    lock = _get_jwt_lock()
    async with lock:
        if _jwt_token and time.monotonic() < _jwt_expiry - 60:
            return _jwt_token
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{PINKFISH_API_URL}/auth/token",
                headers={
                    "X-Api-Key": PINKFISH_API_KEY,
                    "X-Selected-Org": PINKFISH_ORG_ID,
                    "Content-Type": "application/json",
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            token: str = resp.json().get("token", "")
            if not token:
                raise RuntimeError("Pinkfish auth: token missing from response")
            _jwt_token = token
            _jwt_expiry = time.monotonic() + 3600  # 60-min token
            _log.info("Pinkfish JWT refreshed")
            return _jwt_token


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _request_headers(jwt: str, server: str) -> dict[str, str]:
    headers: dict[str, str] = {
        "Authorization": f"Bearer {jwt}",
        "X-Selected-Org": PINKFISH_ORG_ID,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    pcid = _PCID_MAP.get(server, "")
    if pcid:
        headers["X-PinkConnect-Connection-Id"] = pcid
    return headers


def _server_url(server: str) -> str:
    return f"{PINKFISH_MCP_URL}/{server}"


def _tool_name(server: str, original: str) -> str:
    """Prefix tool name with server slug to avoid collisions."""
    return f"{server.replace('-', '_')}__{original}"


# ---------------------------------------------------------------------------
# Pinkfish JSON-RPC helpers
# ---------------------------------------------------------------------------


async def _list_tools(server: str) -> list[dict]:
    """List tools from a Pinkfish MCP server via raw JSON-RPC HTTP."""
    jwt = await _get_jwt()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            _server_url(server),
            headers=_request_headers(jwt, server),
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            timeout=30.0,
        )
        resp.raise_for_status()
        return resp.json().get("result", {}).get("tools", [])


async def _call_tool(server: str, tool_name: str, arguments: dict) -> str:
    """Call a tool on a Pinkfish MCP server via raw JSON-RPC HTTP."""
    jwt = await _get_jwt()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            _server_url(server),
            headers=_request_headers(jwt, server),
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            },
            timeout=60.0,
        )
        resp.raise_for_status()
        result = resp.json().get("result", {})
        content = result.get("content", [])
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
            else:
                parts.append(str(block))
        return "\n".join(parts) if parts else str(result)


# ---------------------------------------------------------------------------
# Dynamic tool registration
# ---------------------------------------------------------------------------


def _register_tool(
    mcp: FastMCP,
    prefixed_name: str,
    description: str,
    input_schema: dict,
    server: str,
    original_name: str,
) -> None:
    """Create a proxy function and register it as a tool on the FastMCP server."""

    async def _impl(**kwargs: object) -> str:
        return await _call_tool(server, original_name, dict(kwargs))

    _impl.__name__ = prefixed_name
    _impl.__doc__ = description or f"Call {original_name} on Pinkfish {server}"

    # Build an explicit signature so the LLM sees parameter names and defaults
    props: dict[str, object] = (
        input_schema.get("properties", {}) if isinstance(input_schema, dict) else {}
    )
    required: set[str] = set(
        input_schema.get("required", []) if isinstance(input_schema, dict) else []
    )
    params: list[inspect.Parameter] = []
    for pname in props:
        default = inspect.Parameter.empty if pname in required else None
        params.append(
            inspect.Parameter(
                pname,
                inspect.Parameter.KEYWORD_ONLY,
                default=default,
                annotation=str,
            )
        )
    if params:
        sig = inspect.Signature(params, return_annotation=str)
        _impl.__signature__ = sig  # type: ignore[attr-defined]
        _impl.__annotations__ = {p.name: str for p in params}
        _impl.__annotations__["return"] = str

    mcp.tool()(_impl)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def create_pinkfish_mcp_server() -> FastMCP:
    """Create the Pinkfish FastMCP proxy server.

    Allows both localhost and host.containers.internal as valid Host headers
    so LiteLLM running in Podman can reach the hub on the host machine.
    """
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "127.0.0.1:*",
            "localhost:*",
            "[::1]:*",
            "host.containers.internal:*",
            "host.docker.internal:*",
        ],
    )
    return FastMCP("pinkfish", stateless_http=True, transport_security=security)


async def load_pinkfish_tools(mcp: FastMCP) -> int:
    """Discover and register all configured Pinkfish tools on *mcp*.

    Should be called once at hub startup inside *_startup_registration*.
    Returns the total number of tools registered.
    """
    if not PINKFISH_API_KEY:
        _log.warning("PINKFISH_API_KEY not set — Pinkfish MCP tools unavailable")
        return 0

    total = 0
    for server in _SERVERS:
        # Application servers (Salesforce, Excel) need a PCID to be useful
        if server in _PCID_MAP and not _PCID_MAP[server]:
            _log.warning("Skipping Pinkfish '%s' — PCID not configured", server)
            continue
        try:
            tools = await _list_tools(server)
            for t in tools:
                raw = t.get("name", "")
                if not raw:
                    continue
                _register_tool(
                    mcp,
                    _tool_name(server, raw),
                    t.get("description", ""),
                    t.get("inputSchema", {}),
                    server,
                    raw,
                )
                total += 1
            _log.info("Loaded %d tools from Pinkfish '%s'", len(tools), server)
        except Exception:
            _log.exception("Failed to load Pinkfish tools from '%s'", server)

    _log.info("Pinkfish proxy loaded %d tools total", total)
    return total
