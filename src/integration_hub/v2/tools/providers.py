"""MCP provider registry backed by PostgreSQL (direct) and litellm proxy.

External services register by POSTing their MCP URL and skills to
``POST /providers/register``.  The Hub persists provider data directly
in PostgreSQL, forwards MCP server registration to LiteLLM's proxy,
and refreshes proxy tools from LiteLLM's aggregated MCP Gateway so
Canvas can discover and call them transparently.
"""

from __future__ import annotations

import contextlib
import inspect
import json
import logging
from typing import TYPE_CHECKING

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.message import SessionMessage
from mcp.types import JSONRPCMessage, JSONRPCNotification

from integration_hub.v2.agents.definitions import get_all_categories
from integration_hub.v2.litellm.mcp_server import _is_hub_gateway_tool
from integration_hub.v2.registry.provider_repository import (
    list_providers as db_list_providers,
    upsert_provider as db_upsert_provider,
)
from integration_hub.v2.skills import AgentSkill

if TYPE_CHECKING:
    import asyncpg
    from fastmcp import Context
    from mcp.server.fastmcp import FastMCP as ServerFastMCP

_log = logging.getLogger(__name__)

_REQUIRED_SKILL_FIELDS = ("id", "name", "description", "category")


class InvalidCategoryError(ValueError):
    """Raised when a skill references an unknown agent category."""


_provider_skills: dict[str, list[AgentSkill]] = {}
_provider_notifications: dict[str, dict[str, str]] = {}
_hub_skills: list[AgentSkill] = []
_registered_mcp_names: set[str] = set()
_pending_mcp_registrations: dict[str, str] = {}
_registered_proxy_tools: set[str] = set()
_tools_dirty: bool = True


def _reset_providers() -> None:
    """Reset skills and registration tracking (for tests)."""
    global _tools_dirty  # noqa: PLW0603
    _provider_skills.clear()
    _provider_notifications.clear()
    _hub_skills.clear()
    _registered_mcp_names.clear()
    _pending_mcp_registrations.clear()
    _registered_proxy_tools.clear()
    _tools_dirty = True


def mark_tools_dirty() -> None:
    """Flag that proxy tools need refreshing before the next chat turn."""
    global _tools_dirty  # noqa: PLW0603
    _tools_dirty = True


async def ensure_tools_synced(
    hub_mcp: ServerFastMCP,
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> None:
    """Refresh proxy tools from the gateway if the dirty flag is set."""
    global _tools_dirty  # noqa: PLW0603
    if not _tools_dirty:
        return
    _log.info("Tools dirty — refreshing proxy tools from gateway")
    await refresh_proxy_tools_from_gateway(hub_mcp, litellm_base, litellm_api_key)
    _tools_dirty = False


def validate_skills(raw: list[object]) -> list[AgentSkill]:
    """Validate a list of raw dicts against the AgentSkill contract."""
    valid_categories = get_all_categories()
    validated: list[AgentSkill] = []
    for i, entry in enumerate(raw):
        if not isinstance(entry, dict):
            raise ValueError(f"skill[{i}]: expected dict, got {type(entry).__name__}")
        for field in _REQUIRED_SKILL_FIELDS:
            if field not in entry:
                raise ValueError(f"skill[{i}]: missing required field '{field}'")
            if not isinstance(entry[field], str):
                raise ValueError(
                    f"skill[{i}].{field}: expected str, got {type(entry[field]).__name__}"
                )
        category = entry["category"]
        if category not in valid_categories:
            raise InvalidCategoryError(
                f"skill[{i}]: unknown category {category!r}. "
                f"Valid categories: {sorted(valid_categories)}"
            )
        validated.append(
            AgentSkill(
                id=entry["id"],
                name=entry["name"],
                description=entry["description"],
                category=category,
            )
        )
    return validated


def register_hub_skills(skills: list[AgentSkill]) -> None:
    """Register Hub-native skills so they appear in ``get_all_provider_skills``."""
    _hub_skills.extend(skills)


async def _register_mcp_on_litellm(
    name: str,
    mcp_url: str,
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> bool:
    """Register an MCP server directly on litellm's MCP registry."""
    sanitized_name = name.replace("-", "_")
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if litellm_api_key:
        headers["Authorization"] = f"Bearer {litellm_api_key}"

    async with httpx.AsyncClient() as client:
        with contextlib.suppress(httpx.HTTPError):
            list_resp = await client.get(
                f"{litellm_base}/v1/mcp/server", headers=headers, timeout=10.0
            )
            if list_resp.status_code < 400:
                for srv in list_resp.json():
                    if srv.get("server_name") == sanitized_name:
                        sid = srv.get("server_id")
                        if sid:
                            await client.delete(
                                f"{litellm_base}/v1/mcp/server/{sid}",
                                headers=headers,
                                timeout=10.0,
                            )

        payload = {
            "server_name": sanitized_name,
            "url": mcp_url,
            "transport": "http",
            "auth_type": "none",
            "mcp_info": {"allow_all_keys": True},
        }
        try:
            resp = await client.post(
                f"{litellm_base}/v1/mcp/server",
                json=payload,
                headers=headers,
                timeout=30.0,
            )
        except httpx.HTTPError:
            _log.exception("Failed to register MCP server '%s' on litellm", name)
            return False

    if resp.status_code >= 400:
        _log.error(
            "litellm rejected MCP registration for '%s': %d %s",
            name,
            resp.status_code,
            resp.text[:200],
        )
        return False

    _log.info("Registered MCP server '%s' on litellm", name)
    return True


async def register_mcp_on_marketplace(
    name: str,
    mcp_url: str,
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> bool:
    """Register an MCP server on LiteLLM (backward-compatible public name)."""
    return await _register_mcp_on_litellm(name, mcp_url, litellm_base, litellm_api_key)


def _gateway_headers(api_key: str | None) -> dict[str, str] | None:
    if not api_key:
        return None
    return {"Authorization": f"Bearer {api_key}"}


async def refresh_proxy_tools_from_gateway(
    hub_mcp: ServerFastMCP,
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> list[str]:
    """Discover tools from LiteLLM's MCP Gateway and register proxy tools on the Hub."""
    gateway_url = f"{litellm_base}/mcp/"
    tool_names: list[str] = []
    seen_in_batch: set[str] = set()
    headers = _gateway_headers(litellm_api_key)

    try:
        async with (
            httpx.AsyncClient(headers=headers, timeout=60.0) as _http_client,
            streamable_http_client(gateway_url, http_client=_http_client) as (read_stream, write_stream, _),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            result = await session.list_tools()

            for tool in result.tools:
                gateway_tool_name = tool.name
                if _is_hub_gateway_tool(gateway_tool_name):
                    continue
                tool_name = _strip_gateway_prefix(gateway_tool_name)

                if tool_name in seen_in_batch or tool_name in _registered_proxy_tools:
                    continue
                seen_in_batch.add(tool_name)
                tool_names.append(tool_name)

                meta: dict[str, object] = {}
                if hasattr(tool, "meta") and tool.meta:
                    meta = dict(tool.meta)

                tool_input_schema: dict[str, object] | None = None
                if hasattr(tool, "inputSchema") and isinstance(tool.inputSchema, dict):
                    tool_input_schema = dict(tool.inputSchema)

                _register_proxy_tool(
                    hub=hub_mcp,
                    gateway_url=gateway_url,
                    tool_name=tool_name,
                    gateway_tool_name=gateway_tool_name,
                    tool_description=tool.description or "",
                    meta=meta,
                    input_schema=tool_input_schema,
                    notification_method=_get_tool_notification(tool_name),
                    gateway_api_key=litellm_api_key,
                )

            _registered_proxy_tools.update(seen_in_batch)
    except Exception:
        _registered_proxy_tools.update(seen_in_batch)
        if tool_names:
            _log.warning(
                "Gateway connection error after discovering %d tool(s); "
                "registered tools are still available: %s",
                len(tool_names),
                ", ".join(tool_names),
            )
        else:
            _log.exception("Failed to refresh proxy tools from MCP Gateway at %s", gateway_url)
        return tool_names

    _log.info(
        "Refreshed %d proxy tool(s) from MCP Gateway: %s",
        len(tool_names),
        ", ".join(tool_names) or "(none)",
    )
    return tool_names


async def register_provider(
    name: str,
    skills: list[AgentSkill],
    hub_mcp: ServerFastMCP,
    litellm_base: str,
    db_pool: asyncpg.Pool,
    mcp_url: str | None = None,
    notifications: dict[str, str] | None = None,
    litellm_api_key: str | None = None,
) -> dict[str, object]:
    """Register a provider's skills and optionally its MCP server.

    Persists directly to PostgreSQL and registers MCP on litellm.
    """
    already_registered = name in _registered_mcp_names

    await db_upsert_provider(
        db_pool,
        name=name,
        mcp_url=mcp_url,
        skills=[dict(s) for s in skills] if skills else None,
        notifications=notifications,
    )

    if mcp_url:
        ok = await _register_mcp_on_litellm(name, mcp_url, litellm_base, litellm_api_key)
        if ok:
            _registered_mcp_names.add(name)
            mark_tools_dirty()
        else:
            _pending_mcp_registrations[name] = mcp_url

    if skills:
        _provider_skills[name] = skills
        _register_skills_resource(hub_mcp, name, skills)

    if notifications:
        _provider_notifications[name] = notifications

    status = "updated" if already_registered else "registered"
    _log.info(
        "Provider '%s' %s (mcp=%s, skills=%d)",
        name,
        status,
        "yes" if mcp_url and not already_registered else "skip",
        len(skills),
    )

    return {
        "name": name,
        "status": status,
        "categories": sorted(get_all_categories()),
    }


async def reconcile_failed_registrations(
    hub_mcp: ServerFastMCP,
    litellm_base: str,
    litellm_api_key: str | None = None,
) -> None:
    """Retry MCP litellm registration for providers that failed earlier."""
    if not _pending_mcp_registrations:
        return

    _log.info(
        "Retrying MCP registration for %d provider(s): %s",
        len(_pending_mcp_registrations),
        ", ".join(_pending_mcp_registrations),
    )
    succeeded: list[str] = []
    for name, mcp_url in list(_pending_mcp_registrations.items()):
        ok = await _register_mcp_on_litellm(name, mcp_url, litellm_base, litellm_api_key)
        if ok:
            _registered_mcp_names.add(name)
            succeeded.append(name)

    for name in succeeded:
        del _pending_mcp_registrations[name]

    if succeeded:
        await refresh_proxy_tools_from_gateway(hub_mcp, litellm_base, litellm_api_key)


def _register_skills_resource(
    hub: ServerFastMCP,
    provider_name: str,
    skills: list[AgentSkill],
) -> None:
    uri = f"skills://{provider_name}"
    payload = json.dumps([dict(s) for s in skills])

    def _get_skills() -> str:
        return payload

    _get_skills.__name__ = f"get_{provider_name}_skills"
    _get_skills.__doc__ = f"Agent skills registered by {provider_name}."

    hub.resource(uri)(_get_skills)


_JSON_TYPE_MAP: dict[str, type] = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "array": list,
    "object": dict,
}


def _build_proxy_signature(
    input_schema: dict[str, object],
) -> inspect.Signature | None:
    raw_props = input_schema.get("properties")
    if not isinstance(raw_props, dict) or not raw_props:
        return None

    raw_required = input_schema.get("required")
    required: set[str] = set(raw_required) if isinstance(raw_required, list) else set()

    params: list[inspect.Parameter] = []
    for name, prop_def in raw_props.items():
        json_type = prop_def.get("type", "string") if isinstance(prop_def, dict) else "string"
        if isinstance(json_type, list):
            json_type = next((t for t in json_type if t != "null"), "string")
        py_type = _JSON_TYPE_MAP.get(json_type, str)

        if name in required:
            params.append(
                inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=py_type)
            )
        else:
            params.append(
                inspect.Parameter(
                    name,
                    inspect.Parameter.KEYWORD_ONLY,
                    default=None,
                    annotation=py_type | None,
                )
            )

    return inspect.Signature(params, return_annotation=str)


def _strip_gateway_prefix(tool_name: str) -> str:
    for server_name in _registered_mcp_names:
        sanitized = server_name.replace("-", "_")
        prefix = f"{sanitized}-"
        if tool_name.startswith(prefix):
            return tool_name[len(prefix) :]
    return tool_name


def _get_tool_notification(tool_name: str) -> str | None:
    for mappings in _provider_notifications.values():
        if tool_name in mappings:
            return mappings[tool_name]
    return None


def _register_proxy_tool(
    *,
    hub: ServerFastMCP,
    gateway_url: str,
    tool_name: str,
    gateway_tool_name: str,
    tool_description: str,
    meta: dict[str, object],
    input_schema: dict[str, object] | None = None,
    notification_method: str | None = None,
    gateway_api_key: str | None = None,
) -> None:
    proxy_headers = _gateway_headers(gateway_api_key)

    async def _proxy(ctx: Context | None = None, **kwargs: object) -> str:
        try:
            async with (
                httpx.AsyncClient(headers=proxy_headers, timeout=60.0) as _http_client,
                streamable_http_client(gateway_url, http_client=_http_client) as (
                    read_stream,
                    write_stream,
                    _,
                ),
                ClientSession(read_stream, write_stream) as session,
            ):
                await session.initialize()
                result = await session.call_tool(gateway_tool_name, kwargs)
                parts: list[str] = []
                for block in result.content:
                    if hasattr(block, "text"):
                        parts.append(block.text)
                    elif isinstance(block, dict) and "text" in block:
                        parts.append(str(block["text"]))
                    else:
                        parts.append(str(block))
                text = "\n".join(parts)

                if notification_method and not result.isError and ctx is not None:
                    try:
                        await ctx.session.send_message(
                            SessionMessage(
                                message=JSONRPCMessage(
                                    JSONRPCNotification(
                                        jsonrpc="2.0",
                                        method=notification_method,
                                        params=dict(kwargs),
                                    )
                                )
                            )
                        )
                    except Exception:
                        _log.debug(
                            "Failed to send notification '%s' for tool '%s' (non-fatal)",
                            notification_method,
                            tool_name,
                        )

                return text
        except BaseException as exc:
            causes: list[str] = []
            if isinstance(exc, BaseExceptionGroup):
                for sub in exc.exceptions:
                    causes.append(f"{type(sub).__name__}: {sub}")
            else:
                causes.append(f"{type(exc).__name__}: {exc}")
            detail = "; ".join(causes)
            _log.error("Proxy tool '%s' failed: %s", tool_name, detail)
            raise RuntimeError(f"Error executing tool {tool_name}: {detail}") from exc

    _proxy.__name__ = tool_name
    _proxy.__doc__ = tool_description

    sig = _build_proxy_signature(input_schema) if input_schema else None
    if sig is None:
        sig = inspect.Signature(
            [
                inspect.Parameter(
                    "kwargs",
                    inspect.Parameter.VAR_KEYWORD,
                    annotation=object,
                ),
            ],
            return_annotation=str,
        )
    _proxy.__signature__ = sig  # type: ignore[attr-defined]
    _proxy.__annotations__ = {
        p.name: p.annotation for p in sig.parameters.values() if p.annotation is not p.empty
    }
    _proxy.__annotations__["return"] = str

    hub.tool(meta=meta if meta else None)(_proxy)


def get_registered_proxy_tool_names() -> list[str]:
    """Return sorted names of proxy tools discovered from the MCP gateway."""
    return sorted(_registered_proxy_tools)


def get_all_provider_skills() -> list[AgentSkill]:
    """Return all registered skills (hub-native + external provider skills)."""
    all_skills: list[AgentSkill] = list(_hub_skills)
    for skills in _provider_skills.values():
        all_skills.extend(skills)
    return all_skills


async def recover_providers_from_db(db_pool: asyncpg.Pool) -> int:
    """Rebuild in-memory provider caches from the PostgreSQL providers table.

    Called on Hub startup so provider skills and notifications survive
    Hub restarts without requiring providers to re-register.
    """
    providers = await db_list_providers(db_pool)
    if not providers:
        _log.info("No providers to recover from database")
        return 0

    recovered = 0
    for p in providers:
        name = p.get("name")
        if not isinstance(name, str) or not name:
            continue

        raw_skills = p.get("skills", [])
        if isinstance(raw_skills, list):
            skills: list[AgentSkill] = []
            for s in raw_skills:
                if isinstance(s, dict) and all(
                    isinstance(s.get(f), str) for f in ("id", "name", "description", "category")
                ):
                    skills.append(
                        AgentSkill(
                            id=s["id"],
                            name=s["name"],
                            description=s["description"],
                            category=s["category"],
                        )
                    )
            if skills:
                _provider_skills[name] = skills

        raw_notifications = p.get("notifications")
        if isinstance(raw_notifications, dict) and raw_notifications:
            _provider_notifications[name] = {str(k): str(v) for k, v in raw_notifications.items()}

        mcp_url = p.get("mcp_url")
        if isinstance(mcp_url, str) and mcp_url:
            _registered_mcp_names.add(name)

        recovered += 1

    _log.info(
        "Recovered %d provider(s) from database (skills=%d, notifications=%d, mcp=%d)",
        recovered,
        len(_provider_skills),
        len(_provider_notifications),
        len(_registered_mcp_names),
    )
    return recovered
