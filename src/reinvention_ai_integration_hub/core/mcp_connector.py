"""
MCP Connector
HTTP-based connector for LiteLLM proxy with MCP server integration.

Tools are fetched dynamically from LiteLLM's MCP registry at runtime.
No tool definitions are hardcoded — any MCP tool registered in LiteLLM
is automatically available to the LLM.
"""

import asyncio
import copy
import json
import logging
import os
import re
import time
import uuid
from collections.abc import AsyncIterator
from contextvars import ContextVar, Token

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from fastapi import HTTPException
from models.chat_completion import ChatCompletionRequest, ChatCompletionResponse
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

_litellm_user_context: ContextVar[str | None] = ContextVar(
    "litellm_user_context",
    default=None,
)


def set_litellm_user_context(user_id: str | None) -> Token:
    """Set request-scoped LiteLLM user attribution for nested/internal calls."""
    normalized = (user_id or "").strip() or None
    return _litellm_user_context.set(normalized)


def reset_litellm_user_context(token: Token) -> None:
    """Reset request-scoped LiteLLM user attribution."""
    _litellm_user_context.reset(token)


def get_litellm_user_context() -> str | None:
    """Return request-scoped LiteLLM user attribution, if available."""
    return _litellm_user_context.get()


def litellm_headers(
    *,
    api_key: str | None,
    feature: str,
    transaction_id: str | None = None,
    product_caller: str | None = None,
) -> dict[str, str]:
    """Build standard LiteLLM headers (auth + telemetry tags + spend metadata)."""
    txn = (transaction_id or "").strip() or str(uuid.uuid4())
    env = os.environ.get("APP_ENV", "local")
    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "x-transactionId": txn,
        "x-litellm-tags": f"feature:{feature},env:{env}",
        "x-litellm-spend-logs-metadata": json.dumps({"ih_correlation_id": txn}),
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if product_caller:
        headers["x-productCaller"] = product_caller
    return headers


def ensure_user(
    payload: dict,
    fallback_user_id: str | None = None,
) -> None:
    """Ensure the LiteLLM payload has a valid, non-empty end-user id.

    Resolution order:
      1. ``payload["user"]``
      2. Explicit ``fallback_user_id`` argument
      3. Request-scoped ContextVar set via ``set_litellm_user_context()``

    Raises ``HTTPException(400)`` if none resolves. On the normal chat request
    path this is unreachable — the router validates ``request.user`` at the
    boundary and seeds the ContextVar. The raise is a guardrail for callers
    that run outside the request scope (e.g. background jobs) and forget to
    seed a user id.
    """
    current = payload.get("user")
    current_user = current.strip() if isinstance(current, str) else ""
    if current_user:
        payload["user"] = current_user
        return

    context_user = get_litellm_user_context()
    resolved = (fallback_user_id or context_user or "").strip()
    if resolved:
        payload["user"] = resolved
        return

    logger.error(
        "[LITELLM_USER] Missing 'user' for LiteLLM call — "
        "payload.user=%r, fallback=%r, context=%r",
        current,
        fallback_user_id,
        context_user,
    )
    raise HTTPException(
        status_code=400,
        detail="LiteLLM call rejected: a non-empty end-user id is required.",
    )

# HTTP session with connection pooling and retry strategy to avoid creating
# many short-lived TCP connections which can overwhelm upstream providers.
# Pool sizes can be tuned via env vars if needed.
_HTTP_POOL_MAXSIZE = int(os.getenv("IH_HTTP_POOL_MAXSIZE", "20"))
_HTTP_POOL_CONNECTIONS = int(os.getenv("IH_HTTP_POOL_CONNECTIONS", "10"))
_HTTP_RETRY_TOTAL = int(os.getenv("IH_HTTP_RETRY_TOTAL", "2"))
_HTTP_RETRY_BACKOFF_FACTOR = float(os.getenv("IH_HTTP_RETRY_BACKOFF", "0.5"))

# Module-level session shared across MCPConnector instances
_http_session = requests.Session()
retry_strategy = Retry(
    total=_HTTP_RETRY_TOTAL,
    connect=_HTTP_RETRY_TOTAL,  # retry on connection errors (stale sockets, refused)
    read=0,  # do NOT retry on read/response timeout — LLM work may
    # already be in flight; retrying duplicates the request
    status_forcelist=(429, 500, 502, 503, 504),
    allowed_methods=("HEAD", "GET", "OPTIONS", "POST"),
    backoff_factor=_HTTP_RETRY_BACKOFF_FACTOR,
)
adapter = HTTPAdapter(
    pool_connections=_HTTP_POOL_CONNECTIONS,
    pool_maxsize=_HTTP_POOL_MAXSIZE,
    max_retries=retry_strategy,
)
_http_session.mount("https://", adapter)
_http_session.mount("http://", adapter)

# Retry configuration for LiteLLM connection timeouts
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2  # Initial delay, increases exponentially

# ---------------------------------------------------------------------------
# Module-level MCP tool registry cache
# Shared across all MCPConnector instances. Populated on first request,
# refreshed after TTL expires. MCPExecutor reads tool_server_map via
# get_tool_server_map() to route execution to the correct MCP server.
# ---------------------------------------------------------------------------
_MCP_CACHE_TTL_SECONDS = int(os.getenv("MCP_TOOL_CACHE_TTL_SECONDS", "1800"))

_mcp_tool_registry: dict = {
    "tools": [],  # OpenAI-format tool definitions
    "tool_server_map": {},  # tool_name → server_id
    "server_info": {},  # server_id → {server_name, ...} for debug/filtering
    "last_fetched": 0.0,
    "ttl_seconds": _MCP_CACHE_TTL_SECONDS,
    "last_stale_check": 0.0,  # cooldown for stale-cache re-fetch attempts
}

# ---------------------------------------------------------------------------
# Fields to strip from agent metadata before LLM inference (token optimization)
# These fields are for display purposes only and don't help LLM reasoning
# ---------------------------------------------------------------------------
_AGENT_METADATA_EXCLUDE_KEYS = {
    "marketplaceInfo",
    "marketplace_info",
}


def _strip_marketplace_info_from_json(json_str: str) -> str:
    """
    Remove marketplaceInfo/marketplace_info fields from JSON content in messages.

    This reduces token usage by stripping display-only metadata that doesn't
    aid LLM inference. The changes are done via JSON parsing to ensure safety.

    Args:
        json_str: JSON string that may contain agent metadata with marketplaceInfo

    Returns:
        JSON string with marketplaceInfo fields removed
    """
    try:
        data = json.loads(json_str)
        _remove_marketplace_info_recursive(data)
        return json.dumps(data)
    except (json.JSONDecodeError, TypeError):
        # Not valid JSON, return as-is
        return json_str


def _remove_marketplace_info_recursive(obj) -> None:
    """Recursively remove marketplaceInfo keys from a nested dict/list structure."""
    if isinstance(obj, dict):
        # Remove the excluded keys at this level
        for key in list(obj.keys()):
            if key in _AGENT_METADATA_EXCLUDE_KEYS:
                del obj[key]
            else:
                _remove_marketplace_info_recursive(obj[key])
    elif isinstance(obj, list):
        for item in obj:
            _remove_marketplace_info_recursive(item)


def _sanitize_messages_for_llm(messages: list[dict]) -> list[dict]:
    """
    Sanitize messages before sending to LLM by removing token-heavy display-only fields.

    Specifically:
    - Removes marketplaceInfo from any JSON blocks found in message content.
    - Strips <!-- EXECUTION_PAYLOAD --> HTML comments that contain full agent
      matching data (agent cards, runtime configs, credentials). This data is
      backend-only metadata used for execution routing and is not needed by
      the LLM for conversation reasoning.
    - Strips <!-- workflow_id: ... --> HTML comments (backend tracking only).

    Args:
        messages: List of message dicts from ChatCompletionRequest

    Returns:
        Sanitized messages with display-only / backend-only data stripped
    """
    sanitized = []

    for msg in messages:
        msg_copy = copy.deepcopy(msg)
        content = msg_copy.get("content", "")

        if isinstance(content, str) and content:
            # ── Fix 1: Strip <!-- EXECUTION_PAYLOAD --> HTML comments ──
            # These contain full agent-matching results (agent cards, runtime
            # configs, API keys) appended by the backend for execution routing.
            # The LLM does not need this data and it consumes huge token counts.
            content = re.sub(
                r"<!--\s*EXECUTION_PAYLOAD\s*```(?:json)?\s*[\s\S]*?```\s*-->",
                "",
                content,
            )

            # ── Fix 2: Strip <!-- workflow_id: ... --> HTML comments ──
            # Backend tracking metadata not needed by the LLM.
            content = re.sub(
                r"<!--\s*workflow_id:\s*[^>]*?-->",
                "",
                content,
            )

            # Clean up any trailing whitespace left after stripping
            content = content.rstrip()

            # Look for JSON blocks in the content (```json ... ``` or bare JSON)
            # Pattern 1: ```json ... ```
            def replace_json_block(match):
                json_str = match.group(1)
                sanitized_json = _strip_marketplace_info_from_json(json_str)
                return f"```json\n{sanitized_json}\n```"

            content = re.sub(r"```json\s*([\s\S]*?)\s*```", replace_json_block, content)

            # Pattern 2: Bare JSON arrays that look like execution payloads
            # Match [ ... ] that contain "agentMetadata" or "primaryAgent"
            def replace_bare_json(match):
                json_str = match.group(0)
                if "marketplaceInfo" in json_str or "marketplace_info" in json_str:
                    return _strip_marketplace_info_from_json(json_str)
                return json_str

            # Only process if there's likely marketplace info to strip
            if "marketplaceInfo" in content or "marketplace_info" in content:
                content = re.sub(
                    r'\[\s*\{[\s\S]*?"agentMetadata"[\s\S]*?\}\s*\]',
                    replace_bare_json,
                    content,
                )

            msg_copy["content"] = content

        sanitized.append(msg_copy)

    return sanitized


def get_tool_server_map() -> dict[str, str]:
    """Return the current tool_name → server_id mapping.

    Called by MCPExecutor to resolve which MCP server owns a tool.
    """
    return _mcp_tool_registry["tool_server_map"]


class MCPConnector:
    """HTTP-based connector for LiteLLM with MCP backend"""

    def __init__(
        self,
        tenant_config: TenantConfig,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        include_mcp_tools: bool = True,
        feature: str = "journey",
    ):
        """
        Initialize MCP Connector

        Args:
            tenant_config: Tenant configuration with LiteLLM and MCP details
            transaction_id: Transaction ID for tracking
            product_caller: Product caller identifier
            include_mcp_tools: Whether to inject MCP tools into the payload.
                Set to False for pure text-in/JSON-out calls (e.g. agent matching)
                to avoid unnecessary token overhead and latency.
            feature: Telemetry tag describing the reason for this LiteLLM call
                (e.g. "journey", "ask", "intent_classify"). Sent as part of
                ``x-litellm-tags`` for spend-log attribution.
        """
        self.tenant_config = tenant_config
        self.proxy_url = tenant_config.litellm_proxy_url.rstrip("/")
        self.api_key = tenant_config.litellm_api_key
        self.mcp_server_urls = tenant_config.mcp_server_urls
        self.transaction_id = transaction_id
        self.product_caller = product_caller
        self.include_mcp_tools = include_mcp_tools
        self.feature = feature
        self.timeout = int(os.getenv("MCP_CONNECTOR_TIMEOUT", "1800"))

        logger.info(
            f"Initialized MCP Connector - proxy: {self.proxy_url}"
            + (" (tools disabled)" if not include_mcp_tools else "")
        )

    def _get_headers(self) -> dict:
        return litellm_headers(
            api_key=self.api_key,
            feature=self.feature,
            transaction_id=self.transaction_id,
            product_caller=self.product_caller,
        )

    # ------------------------------------------------------------------
    # Dynamic MCP tool discovery
    # ------------------------------------------------------------------
    def _fetch_mcp_tools(self) -> list[dict]:
        """Fetch all registered MCP tools from LiteLLM and cache them.

        Queries /v1/mcp/server to discover servers, then /mcp-rest/tools/list
        for each server. Results are cached module-wide for `ttl_seconds`.
        Returns tools in OpenAI function-calling format.
        """
        global _mcp_tool_registry

        now = time.time()
        cache_age = now - _mcp_tool_registry["last_fetched"]
        if (
            _mcp_tool_registry["tools"]
            and cache_age < _mcp_tool_registry["ttl_seconds"]
        ):
            logger.debug(
                f"Using cached MCP tools ({len(_mcp_tool_registry['tools'])} tools, "
                f"age={cache_age:.0f}s)"
            )
            return _mcp_tool_registry["tools"]

        headers = self._get_headers()
        openai_tools: list[dict] = []
        server_map: dict[str, str] = {}
        server_info: dict[str, dict] = {}

        try:
            # Step 1 — discover all registered MCP servers
            servers_url = f"{self.proxy_url}/v1/mcp/server"
            logger.info(f"Fetching MCP servers from {servers_url}")
            servers_resp = _http_session.get(servers_url, headers=headers, timeout=15)
            servers_resp.raise_for_status()
            servers_data = servers_resp.json()

            # Handle both flat list and wrapped {"data": [...]} responses
            if isinstance(servers_data, list):
                servers = servers_data
            elif isinstance(servers_data, dict):
                servers = servers_data.get("data", servers_data.get("servers", []))
            else:
                servers = []

            logger.info(f"Discovered {len(servers)} MCP server(s) in LiteLLM")

            # Step 2 — fetch tools from all servers concurrently
            def _fetch_single_server(server: dict) -> tuple[str, str, list]:
                """Fetch tools for one server; returns (server_id, server_name, tools_list)."""
                sid = server.get("server_id") or server.get("id")
                sname = server.get("server_name") or server.get("name", sid)
                if not sid:
                    logger.warning(f"Skipping server with no id: {server}")
                    return ("", sname, [])
                try:
                    tools_url = f"{self.proxy_url}/mcp-rest/tools/list"
                    tools_resp = _http_session.get(
                        tools_url,
                        params={"server_id": sid},
                        headers=headers,
                        timeout=15,
                    )
                    tools_resp.raise_for_status()
                    tools_data = tools_resp.json()
                    if isinstance(tools_data, list):
                        return (sid, sname, tools_data)
                    elif isinstance(tools_data, dict):
                        return (sid, sname, tools_data.get("tools", []))
                    return (sid, sname, [])
                except Exception as exc:
                    logger.warning(
                        f"Failed to fetch tools from server '{sname}' ({sid}): {exc}"
                    )
                    return (sid, sname, [])

            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(
                max_workers=min(16, len(servers) or 1)
            ) as executor:
                server_results = list(executor.map(_fetch_single_server, servers))

            for server_id, server_name, tools_list in server_results:
                if not server_id:
                    continue
                server_info[server_id] = {"server_name": server_name}
                for tool in tools_list:
                    tool_name = tool.get("name")
                    if not tool_name:
                        continue
                    openai_tool = {
                        "type": "function",
                        "function": {
                            "name": tool_name,
                            "description": tool.get("description", ""),
                            "parameters": tool.get(
                                "inputSchema",
                                {"type": "object", "properties": {}},
                            ),
                        },
                    }
                    openai_tools.append(openai_tool)
                    server_map[tool_name] = server_id
                logger.info(
                    f"  Server '{server_name}' ({server_id}): {len(tools_list)} tool(s)"
                )

            # Update cache
            _mcp_tool_registry["tools"] = openai_tools
            _mcp_tool_registry["tool_server_map"] = server_map
            _mcp_tool_registry["server_info"] = server_info
            _mcp_tool_registry["last_fetched"] = now

            tool_names = list(server_map.keys())
            logger.info(
                f"MCP tool registry refreshed: {len(openai_tools)} tool(s) "
                f"from {len(servers)} server(s) — {tool_names}"
            )

        except Exception as exc:
            logger.error(f"Failed to fetch MCP servers from LiteLLM: {exc}")
            if _mcp_tool_registry["tools"]:
                logger.info("Falling back to previously cached MCP tools")
                return _mcp_tool_registry["tools"]

        return openai_tools

    def _get_tenant_tools(self) -> list[dict]:
        """Return MCP tools filtered to this tenant's allowed server IDs.

        Ensures the global cache is warm (calls ``_fetch_mcp_tools``), then
        filters the tool list using ``self.mcp_server_urls`` (which holds
        server IDs despite its legacy field name).

        If the tenant has no server IDs configured (empty list), all
        discovered tools are returned for backward compatibility.

        If any allowed server ID is missing from the current cache (i.e. the
        server was registered in LiteLLM after the last cache refresh), the
        cache is invalidated and re-fetched immediately rather than waiting
        for the TTL to expire.
        """
        all_tools = self._fetch_mcp_tools()

        # Build the set of allowed server IDs.  Defensively split any
        # comma-separated values that were stored as a single string
        # (e.g. "id1,id2,id3") into individual IDs.
        allowed_ids: set[str] = set()
        for raw_id in self.mcp_server_urls or []:
            for part in raw_id.split(","):
                part = part.strip()
                if part:
                    allowed_ids.add(part)

        if not allowed_ids:
            # No restriction configured — return everything
            return all_tools

        # ── Stale-cache detection ─────────────────────────────────────────
        # If any allowed server ID is absent from server_info the cache was
        # populated BEFORE that server was registered in LiteLLM.  Force a
        # refresh so the new server's tools become available immediately
        # without waiting for the TTL to expire.
        # A cooldown prevents repeated re-fetches when a server ID is
        # permanently missing (misconfigured or deregistered).
        current_server_info = _mcp_tool_registry.get("server_info", {})
        missing_ids = allowed_ids - set(current_server_info.keys())
        now = time.time()
        stale_cooldown = _mcp_tool_registry["ttl_seconds"]
        time_since_stale_check = now - _mcp_tool_registry.get("last_stale_check", 0.0)
        if missing_ids and time_since_stale_check >= stale_cooldown:
            logger.info(
                "[MCP_FILTER] tenant=%s — %d allowed server(s) not in cache %s; "
                "invalidating cache and re-fetching",
                self.tenant_config.tenant_id,
                len(missing_ids),
                list(missing_ids),
            )
            _mcp_tool_registry["last_stale_check"] = now
            _mcp_tool_registry["last_fetched"] = 0.0  # force TTL expiry
            all_tools = self._fetch_mcp_tools()
        elif missing_ids:
            logger.debug(
                "[MCP_FILTER] tenant=%s — %d missing server(s) %s; "
                "skipping re-fetch (cooldown %.0fs remaining)",
                self.tenant_config.tenant_id,
                len(missing_ids),
                list(missing_ids),
                stale_cooldown - time_since_stale_check,
            )

        server_map = _mcp_tool_registry["tool_server_map"]
        filtered: list[dict] = []
        for tool in all_tools:
            tool_name = tool.get("function", {}).get("name", "")
            sid = server_map.get(tool_name)
            if sid and sid in allowed_ids:
                filtered.append(tool)

        server_info = _mcp_tool_registry.get("server_info", {})
        allowed_names = [
            server_info.get(sid, {}).get("server_name", sid) for sid in allowed_ids
        ]
        logger.info(
            "[MCP_FILTER] tenant=%s — %d/%d tools after server filtering "
            "(allowed_servers=%s)",
            self.tenant_config.tenant_id,
            len(filtered),
            len(all_tools),
            allowed_names,
        )

        # ── Tool-name allowlist (mcp_allowed_tools) ───────────────────────
        # When the tenant specifies an explicit tool-name allowlist, apply it
        # as a second filter on top of the server filter.  An empty list means
        # "no restriction at the tool level".
        allowed_tools: set[str] = set(
            t.strip() for t in (self.tenant_config.mcp_allowed_tools or []) if t.strip()
        )
        if allowed_tools:
            before = len(filtered)
            filtered = [
                t
                for t in filtered
                if t.get("function", {}).get("name", "") in allowed_tools
            ]
            logger.info(
                "[MCP_FILTER] tenant=%s — %d/%d tools after tool-name filtering "
                "(allowed_tools=%s)",
                self.tenant_config.tenant_id,
                len(filtered),
                before,
                sorted(allowed_tools),
            )

        return filtered

    # ------------------------------------------------------------------
    # Model config (config/model_config.json)
    # ------------------------------------------------------------------
    _model_config_cache: dict | None = None

    @classmethod
    def _load_model_config(cls) -> dict:
        """Load and cache model_config.json from the config directory."""
        if cls._model_config_cache is not None:
            return cls._model_config_cache
        config_path = os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "config", "model_config.json"
        )
        config_path = os.path.normpath(config_path)
        try:
            with open(config_path, "r") as f:
                cls._model_config_cache = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            logger.warning(
                "Could not load model_config.json (%s), using empty config", exc
            )
            cls._model_config_cache = {}
        return cls._model_config_cache

    @classmethod
    def _get_model_drop_params(cls, model_name: str) -> list[str]:
        """Return list of parameters to drop for the given model based on config.

        Iterates ``model_groups`` in JSON-declaration order and returns the
        ``drop_params`` of the first group whose ``match_patterns`` contains a
        substring of ``model_name`` (case-insensitive). This means more-specific
        groups (e.g. ``bedrock-claude-opus-4-7``) MUST be declared before
        generic groups (e.g. ``bedrock`` / ``anthropic``) in the config file.

        Within a single group, patterns are evaluated longest-first so a more
        specific pattern wins over a shorter ancestor if both are listed.
        """
        config = cls._load_model_config()
        model_groups = config.get("model_groups", {})
        model_lower = (model_name or "").lower()
        for group_name, group_cfg in model_groups.items():
            if not isinstance(group_cfg, dict):
                continue
            patterns = group_cfg.get("match_patterns", []) or []
            patterns_sorted = sorted(
                (p for p in patterns if isinstance(p, str)),
                key=len,
                reverse=True,
            )
            for pattern in patterns_sorted:
                if pattern.lower() in model_lower:
                    drop_params = group_cfg.get("drop_params", []) or []
                    logger.info(
                        "[MODEL_CONFIG] model='%s' matched group='%s' via "
                        "pattern='%s' — drop_params=%s",
                        model_name,
                        group_name,
                        pattern,
                        drop_params,
                    )
                    return drop_params
        default = config.get("default_drop_params", []) or []
        logger.debug(
            "[MODEL_CONFIG] model='%s' matched no group — using default_drop_params=%s",
            model_name,
            default,
        )
        return default

    @classmethod
    def _get_model_min_max_tokens(cls, model_name: str) -> int | None:
        """Return the minimum ``max_tokens`` floor configured for the given model.

        Some providers (notably OpenAI's GPT-5 / o-series reasoning models)
        consume the entire ``max_tokens`` budget on internal reasoning BEFORE
        emitting any visible content. When callers set very small budgets
        (e.g. 30/50/100 for one-token JSON classifiers) the visible response
        comes back empty and JSON parsing fails.

        For groups that declare ``min_max_tokens`` in ``model_config.json``,
        ``_build_payload`` bumps the request's ``max_tokens`` up to this floor
        so reasoning has enough headroom and the small visible output still
        gets emitted. Returns ``None`` when the matching group has no floor
        configured (or no group matches).
        """
        config = cls._load_model_config()
        model_groups = config.get("model_groups", {})
        model_lower = (model_name or "").lower()
        for group_name, group_cfg in model_groups.items():
            if not isinstance(group_cfg, dict):
                continue
            patterns = group_cfg.get("match_patterns", []) or []
            patterns_sorted = sorted(
                (p for p in patterns if isinstance(p, str)),
                key=len,
                reverse=True,
            )
            for pattern in patterns_sorted:
                if pattern.lower() in model_lower:
                    floor = group_cfg.get("min_max_tokens")
                    if isinstance(floor, int) and floor > 0:
                        logger.debug(
                            "[MODEL_CONFIG] model='%s' group='%s' "
                            "min_max_tokens=%d",
                            model_name,
                            group_name,
                            floor,
                        )
                        return floor
                    return None
        return None

    # ------------------------------------------------------------------
    # Payload construction
    # ------------------------------------------------------------------
    @staticmethod
    def _extended_thinking_enabled() -> bool:
        """Return whether extended thinking is enabled via env flag."""
        return os.getenv("IH_EXTENDED_THINKING_ENABLED", "false").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

    @staticmethod
    def _supports_extended_thinking(model_name: str) -> bool:
        """Check if model supports extended thinking based on env configuration.

        Reads IH_EXTENDED_THINKING_MODELS env var (comma-separated patterns).
        Default: claude-3-7-sonnet,sonnet-4,opus-4,haiku-4

        Examples:
            IH_EXTENDED_THINKING_MODELS="claude-3-7-sonnet,sonnet-4,opus-4"
            IH_EXTENDED_THINKING_MODELS="sonnet,opus"  (matches any sonnet/opus variant)
        """
        default_models = "claude-3-7-sonnet,sonnet-4,opus-4,haiku-4"
        supported_patterns = os.getenv("IH_EXTENDED_THINKING_MODELS", default_models)

        model = model_name.lower()
        patterns = [
            p.strip().lower() for p in supported_patterns.split(",") if p.strip()
        ]

        return any(pattern in model for pattern in patterns)

    @classmethod
    def _build_thinking_config(cls, model_name: str = "") -> dict[str, str | int]:
        """Build thinking config with broad provider compatibility.

        Some LiteLLM backends (notably Bedrock pass-through for Claude model
        groups) reject the optional `display` field. To avoid 400s in shared
        deployments we send only the stable keys here.

        The thinking ``type`` is determined from model_config.json:
        - Models with ``"thinking_type": "adaptive"`` (e.g. opus-4 on Bedrock)
          use ``{"type": "adaptive"}`` which requires no budget_tokens.
        - All other thinking-capable models default to
          ``{"type": "enabled", "budget_tokens": ...}``.
        """
        # Determine thinking type from model config
        thinking_type = "enabled"
        config_data = cls._load_model_config()
        model_groups = config_data.get("model_groups", {})
        model_lower = (model_name or "").lower()
        for _group_name, group_cfg in model_groups.items():
            if not isinstance(group_cfg, dict):
                continue
            patterns = group_cfg.get("match_patterns", []) or []
            for pattern in patterns:
                if isinstance(pattern, str) and pattern.lower() in model_lower:
                    cfg_type = group_cfg.get("thinking_type")
                    if cfg_type:
                        thinking_type = cfg_type
                    break
            else:
                continue
            break

        if thinking_type == "adaptive":
            config: dict[str, str | int] = {"type": "adaptive"}
            logger.info(
                "[EXTENDED_THINKING] Using adaptive thinking for model=%s",
                model_name,
            )
            return config

        budget_raw = os.getenv("IH_EXTENDED_THINKING_BUDGET_TOKENS", "1024")
        try:
            budget_tokens = max(1024, int(budget_raw))
        except ValueError:
            logger.warning(
                "Invalid IH_EXTENDED_THINKING_BUDGET_TOKENS=%s, defaulting to 10000",
                budget_raw,
            )
            budget_tokens = 1024

        config = {
            "type": "enabled",
            "budget_tokens": budget_tokens,
        }
        # TODO : since display is not supported for all llm models and desfult is summarized for clude we will keep its FUTURE IMPLEMENTATION HERE
        display = os.getenv("IH_EXTENDED_THINKING_DISPLAY", "").strip().lower()
        if display:
            logger.info(
                "IH_EXTENDED_THINKING_DISPLAY=%s configured but omitted from payload "
                "for provider compatibility",
                display,
            )

        return config

    def _build_payload(
        self, request: ChatCompletionRequest, stream: bool = False
    ) -> dict:
        """Build request payload, injecting dynamically discovered MCP tools."""
        payload = request.model_dump(exclude_none=True, exclude={"documents"})
        payload["stream"] = stream

        # Use the request's max_tokens if explicitly provided; otherwise default to 8192.
        if not payload.get("max_tokens"):
            payload["max_tokens"] = 8192

        # Sanitize messages to remove token-heavy display-only fields (e.g., marketplaceInfo)
        # This reduces token usage without affecting LLM reasoning quality
        if "messages" in payload:
            payload["messages"] = _sanitize_messages_for_llm(payload["messages"])

        ensure_user(payload, fallback_user_id=getattr(request, "user", None))

        payload.pop("agentic_mode", None)
        payload.pop("journey_builder_mode", None)
        payload.pop("planning_mode", None)
        payload.pop("chat_id", None)
        payload.pop("ask_mode", None)
        payload.pop("workflow_ask_mode", None)
        payload.pop("workflow_journey_id", None)
        payload.pop("itsm_mode", None)
        # Internal-only routing fields — must never reach LiteLLM/Bedrock
        payload.pop("active_skill", None)
        payload.pop("conversation_summary", None)
        payload.pop("workflow_id", None)

        # Model-specific parameter filtering (config-driven).
        # Reads config/model_config.json to determine which params to drop per model group.
        model_name = payload.get("model", "").lower()
        _drop_params = self._get_model_drop_params(model_name)
        if _drop_params:
            removed_params = []
            for param in _drop_params:
                if param in payload:
                    removed_params.append(f"{param}={payload[param]}")
                    payload.pop(param, None)
            if removed_params:
                logger.info(
                    f"Removed unsupported parameters from payload for {model_name}: "
                    f"{', '.join(removed_params)}"
                )

        # Model-specific max_tokens floor (config-driven).
        # Reasoning models (GPT-5 / o-series) burn `max_tokens` on internal
        # reasoning before emitting visible content. If a caller sets a tiny
        # budget (e.g. classifier=30/50/100), the response comes back empty.
        # Enforce the per-group floor from model_config.json.
        _min_max_tokens = self._get_model_min_max_tokens(model_name)
        if _min_max_tokens is not None:
            _current = payload.get("max_tokens")
            if not isinstance(_current, int) or _current < _min_max_tokens:
                logger.info(
                    "[MAX_TOKENS_FLOOR] model=%s — bumping max_tokens %s → %d "
                    "(reasoning models need headroom; small classifier budgets "
                    "would otherwise yield empty content)",
                    model_name,
                    _current,
                    _min_max_tokens,
                )
                payload["max_tokens"] = _min_max_tokens

        # Extended thinking is enabled only for streaming calls where the client
        # consumes separate thinking/content SSE events. Internal non-streaming
        # calls (e.g., agent matching) should remain unaffected.
        if self._extended_thinking_enabled() and stream:
            if self._supports_extended_thinking(model_name):
                payload["thinking"] = self._build_thinking_config(model_name)
                # Anthropic requires max_tokens > budget_tokens when thinking is
                # enabled (only relevant for type=enabled, not adaptive).
                _budget = payload["thinking"].get("budget_tokens", 0)
                _current_max = payload.get("max_tokens", 8192)
                if _budget and _current_max <= _budget:
                    payload["max_tokens"] = _budget + 4096
                    logger.info(
                        "[EXTENDED_THINKING] Bumped max_tokens from %d to %d "
                        "(must exceed budget_tokens=%d)",
                        _current_max, payload["max_tokens"], _budget,
                    )
                if "temperature" in payload:
                    payload.pop("temperature", None)
                logger.warning(
                    "🧠 [EXTENDED_THINKING] Enabled for model %s with config=%s (stream_response_builder should emit 'type: thinking' events)",
                    model_name,
                    payload["thinking"],
                )
            else:
                logger.info(
                    "Extended thinking requested but model %s is not in supported set; skipping",
                    model_name,
                )
        elif self._extended_thinking_enabled() and not stream:
            logger.debug(
                "Extended thinking enabled globally but skipped for non-streaming request"
            )

        # Inject dynamically discovered MCP tools (skipped for tool-free callers)
        if self.include_mcp_tools:
            mcp_tools = self._get_tenant_tools()
            if mcp_tools:
                payload["tools"] = mcp_tools
                logger.info(
                    f"Injected {len(mcp_tools)} dynamic MCP tool(s) into payload: "
                    f"{[t['function']['name'] for t in mcp_tools]}"
                )
            else:
                logger.warning(
                    "No MCP tools discovered — LLM will respond without tool calling"
                )
        else:
            logger.debug("MCP tool injection skipped (include_mcp_tools=False)")

        return payload

    async def chat_completion(
        self, request: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        """
        Create chat completion via LiteLLM proxy with MCP backend

        Args:
            request: Chat completion request

        Returns:
            ChatCompletionResponse
        """
        try:
            url = f"{self.proxy_url}/chat/completions"
            headers = self._get_headers()
            payload = self._build_payload(request, stream=False)

            # Log payload details for debugging (truncate large payloads)
            payload_summary = {
                "model": payload.get("model"),
                "num_messages": len(payload.get("messages", [])),
                "has_tools": "tools" in payload,
                "num_tools": len(payload.get("tools", [])) if "tools" in payload else 0,
                "temperature": payload.get("temperature"),
                "thinking": payload.get("thinking"),
                "max_tokens": payload.get("max_tokens"),
                "stream": payload.get("stream"),
                "user": payload.get("user"),
            }
            logger.info(
                f"[ChatCompletion] Sending request to LiteLLM: {payload_summary}"
            )

            # Make async request
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: _http_session.post(
                    url, json=payload, headers=headers, timeout=self.timeout
                ),
            )

            response.raise_for_status()

            # Parse response
            result = response.json()
            logger.debug("Chat completion result: %s", result)

            # Convert to ChatCompletionResponse
            completion_response = ChatCompletionResponse(**result)

            logger.info("Chat completion successful")
            logger.debug("Chat completion response object: %s", completion_response)
            return completion_response

        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response else 500

            # Extract detailed error information from LiteLLM response
            error_detail = {}
            error_text = ""
            try:
                if e.response:
                    error_detail = e.response.json()
                    error_text = f"Response body: {error_detail}"
            except:
                if e.response:
                    error_text = (
                        f"Response text: {e.response.text[:500]}"  # First 500 chars
                    )
                else:
                    error_text = str(e)

            # Log comprehensive error details
            logger.error(
                f"[ChatCompletion] HTTP {status_code} error from LiteLLM:\n"
                f"  URL: {url}\n"
                f"  Model: {request.model}\n"
                f"  Message count: {len(request.messages)}\n"
                f"  Error: {e!s}\n"
                f"  {error_text}"
            )

            # If we have detailed error, use it; otherwise create generic message
            if error_detail:
                detail_msg = error_detail
            else:
                detail_msg = f"LiteLLM error: {error_text}"

            raise HTTPException(status_code=status_code, detail=detail_msg)

        except requests.exceptions.RequestException as e:
            logger.error(
                f"[ChatCompletion] Request error connecting to LiteLLM:\n"
                f"  URL: {url}\n"
                f"  Error: {e!s}"
            )
            raise HTTPException(
                status_code=503, detail=f"Cannot connect to LiteLLM proxy: {e!s}"
            )

        except Exception as e:
            logger.error(
                f"[ChatCompletion] Unexpected error in chat completion:\n"
                f"  Model: {request.model}\n"
                f"  Error type: {type(e).__name__}\n"
                f"  Error: {e!s}",
                exc_info=True,
            )
            raise HTTPException(status_code=500, detail=f"Internal error: {e!s}")

    async def _retry_with_backoff(
        self,
        async_generator_fn,
        *args,
        max_retries=MAX_RETRIES,
        retry_delay=RETRY_DELAY_SECONDS,
    ) -> AsyncIterator[str]:
        """
        Retry wrapper for streaming calls with exponential backoff.

        When a timeout or connection error occurs, waits and retries the request.
        On success, yields all content. On final failure, yields error message.

        Retriable errors (caught and retried):
        - requests.exceptions.Timeout
        - requests.exceptions.ConnectionError

        Non-retriable errors (yielded immediately):
        - requests.exceptions.HTTPError (4xx, 5xx status codes)
        - All other exceptions

        Args:
            async_generator_fn: Async generator function to call (e.g., _make_streaming_request)
            *args: Arguments to pass to the generator function (typically the request)
            max_retries: Number of retry attempts
            retry_delay: Initial delay in seconds (doubles on each retry)

        Yields:
            SSE-formatted strings, or error JSON on failure
        """
        attempt = 0
        last_error = None
        request = args[0] if args else None

        while attempt < max_retries:
            attempt += 1
            try:
                async for chunk in async_generator_fn(*args):
                    yield chunk
                # Success - exit the retry loop
                return

            except (
                requests.exceptions.Timeout,
                requests.exceptions.ConnectionError,
            ) as e:
                last_error = e
                if attempt < max_retries:
                    wait_time = retry_delay * (
                        2 ** (attempt - 1)
                    )  # Exponential backoff: 2, 4, 8 seconds
                    logger.warning(
                        f"[RETRY][mcp_connector] Timeout/connection error "
                        f"(attempt {attempt}/{max_retries}): {e!s}\n"
                        f"                     Retrying in {wait_time}s..."
                    )
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    # All retries exhausted
                    logger.error(
                        f"[RETRY][mcp_connector] All {max_retries} retry attempts "
                        f"failed for LiteLLM request.\n"
                        f"                     Last error: {e!s}\n"
                        f"                     Giving up and returning error to client."
                    )
                    error_msg = {
                        "error": f"LiteLLM connection timeout after {max_retries} retries. The service may be temporarily unavailable. Please try again."
                    }
                    yield f"data: {json.dumps(error_msg)}\n\n"
                    return

            except requests.exceptions.HTTPError as e:
                # Non-retriable HTTP errors (4xx, 5xx) - don't retry
                status_code = e.response.status_code if e.response else 500
                error_detail = {}
                error_text = ""

                try:
                    if e.response is not None:
                        raw_body = e.response.content.decode("utf-8", errors="replace")
                        error_text = f"Response body: {raw_body[:2000]}"
                        try:
                            error_detail = json.loads(raw_body)
                        except json.JSONDecodeError:
                            error_detail = {}
                except Exception as read_err:
                    error_text = f"Could not read response body: {read_err}"

                if not error_text:
                    error_text = str(e)

                logger.error(
                    f"[ChatCompletionStream] HTTP {status_code} error from LiteLLM (non-retriable):\n"
                    f"                     Model: {request.model if request else 'unknown'}\n"
                    f"                     Error: {e!s}\n"
                    f"                     {error_text}"
                )

                error_msg = {
                    "error": f"LiteLLM error: {error_detail if error_detail else error_text}"
                }
                yield f"data: {json.dumps(error_msg)}\n\n"
                return

            except Exception as e:
                # Other non-retriable errors
                logger.error(
                    f"[ChatCompletionStream] Unexpected error in chat completion stream:\n"
                    f"                     Error type: {type(e).__name__}\n"
                    f"                     Error: {e!s}",
                    exc_info=True,
                )
                error_msg = {"error": f"Internal error: {e!s}"}
                yield f"data: {json.dumps(error_msg)}\n\n"
                return

    async def _make_streaming_request(
        self, request: ChatCompletionRequest
    ) -> AsyncIterator[str]:
        """
        Internal method that makes the actual streaming request to LiteLLM.

        This is called by chat_completion_stream, which wraps it with retry logic.

        Args:
            request: Chat completion request

        Yields:
            SSE-formatted strings

        Raises:
            requests.exceptions.Timeout: On read timeout (retriable)
            requests.exceptions.ConnectionError: On connection error (retriable)
            requests.exceptions.HTTPError: On HTTP error (non-retriable)
        """
        url = f"{self.proxy_url}/chat/completions"
        headers = self._get_headers()
        payload = self._build_payload(request, stream=True)

        # Log payload details for debugging
        payload_summary = {
            "model": payload.get("model"),
            "num_messages": len(payload.get("messages", [])),
            "has_tools": "tools" in payload,
            "num_tools": len(payload.get("tools", [])) if "tools" in payload else 0,
            "temperature": payload.get("temperature"),
            "thinking": payload.get("thinking"),
            "max_tokens": payload.get("max_tokens"),
            "stream": payload.get("stream"),
        }
        logger.info(
            f"[ChatCompletionStream] Sending request to LiteLLM: {payload_summary}"
        )
        logger.debug(
            f"[ChatCompletionStream] Full payload: {json.dumps(payload, default=str)}"
        )

        # Stream from LiteLLM
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: _http_session.post(
                url,
                json=payload,
                headers=headers,
                timeout=self.timeout,
                stream=True,
            ),
        )

        response.raise_for_status()

        # Stream SSE events
        for line in response.iter_lines():
            if line:
                decoded_line = line.decode("utf-8")
                if decoded_line.startswith("data: "):
                    data_content = decoded_line[6:]
                    if data_content.strip() != "[DONE]":
                        yield f"data: {data_content}\n\n"

        yield "data: [DONE]\n\n"

    async def chat_completion_stream(
        self, request: ChatCompletionRequest
    ) -> AsyncIterator[str]:
        """
        Create streaming chat completion via LiteLLM proxy with MCP backend.

        Automatically retries on connection timeouts with exponential backoff.
        Non-retriable errors (HTTP 400, 403, etc.) are returned immediately.

        Args:
            request: Chat completion request

        Yields:
            Server-Sent Events with retry logic
        """
        # Use the retry wrapper which will handle timeouts and connection errors
        async for chunk in self._retry_with_backoff(
            self._make_streaming_request, request
        ):
            yield chunk
