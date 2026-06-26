"""
Manifest Transformer Service
Transforms SynOps marketplace agent manifests into Integration Hub AgentRegistryCreate format.
"""

import asyncio
import ipaddress
import json
import logging
import os
import re
import socket
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import httpx

from auth.keycloak import TOKEN_EXCHANGE_AUDIENCES, exchange_token
from models.agent_registry import AgentRegistryCreate

logger = logging.getLogger(__name__)

# Marketplace API used to resolve agent secrets for authenticated agent-card fetch.
MARKETPLACE_API_URL: str = os.getenv("MARKETPLACE_API_URL", "")

# Audience used when exchanging the caller token for a marketplace-scoped token.
MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE: str = os.getenv(
    "MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE", "marketplace-backend-core"
)

# Ensure the marketplace audience is permitted for token exchange.
if MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE:
    TOKEN_EXCHANGE_AUDIENCES.add(MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE)

# Matches a canonical UUID (used as the contributionId / agent_id).
_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def _slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")


def _build_skills(manifest: Dict[str, Any]) -> list:
    """Transform usecases into skills format."""
    usecases = manifest.get("usecases", [])
    skills = []
    for i, uc in enumerate(usecases):
        skill = {
            "id": _slugify(uc.get("title", f"skill-{i+1}")),
            "name": uc.get("title", f"Skill {i+1}"),
            "description": uc.get("description", ""),
            "inputModes": ["text"],
            "outputModes": ["text"],
        }
        skills.append(skill)
    return skills


def _build_tags(manifest: Dict[str, Any]) -> list:
    """Build tags from capabilities and integration lists."""
    tags = []
    tags.extend(manifest.get("capabilities", []))
    tags.extend(manifest.get("integration", []))

    # Deduplicate while preserving order
    seen = set()
    unique_tags = []
    for tag in tags:
        if not tag:
            continue
        tag_lower = tag.lower()
        if tag_lower not in seen:
            seen.add(tag_lower)
            unique_tags.append(tag)
    return unique_tags


def _detect_a2a_method(manifest: Dict[str, Any], fetched_agent_card: Optional[Dict[str, Any]] = None) -> str:
    """Detect the A2A JSON-RPC method to use for this agent.

    Decision order (first match wins):

    1. **Fetched agent card** ``protocolVersion`` — the most authoritative
       source; present when agentAsA2A.enabled=true and the card was fetched.
       0.3+ / 1.x → ``message/send``;  <0.3 → ``tasks/send``.

    2. **Manifest ``agentcarddetails.agentAsA2A`` block** — the declared
       protocol version from the marketplace template when no live card
       was fetched.

    3. **Sample request body text** — legacy heuristic: look for the
       literal strings ``"message/send"`` or ``"tasks/send"`` anywhere
       in the sample request body fields.

    4. **Default** → ``tasks/send`` (conservative; most older agents use it).
    """
    # Helper: parse "major.minor[.patch]" → (major, minor)
    def _ver(v: str) -> tuple:
        parts = (v or "").strip().split(".")
        try:
            return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
        except (ValueError, IndexError):
            return (0, 0)

    def _method_from_version(version_str: str) -> Optional[str]:
        maj, minor = _ver(version_str)
        if maj >= 1 or (maj == 0 and minor >= 3):
            return "message/send"
        if maj == 0 and minor < 3 and version_str:
            return "tasks/send"
        return None  # unparseable / empty

    # 1. Fetched live agent card protocolVersion
    if fetched_agent_card:
        pv = fetched_agent_card.get("protocolVersion") or fetched_agent_card.get("protocol_version") or ""
        result = _method_from_version(pv)
        if result:
            return result

    # 2. Manifest declared agentAsA2A protocol info
    a2a_meta = _get_agent_as_a2a(manifest)
    pv = a2a_meta.get("protocolVersion") or a2a_meta.get("protocol_version") or ""
    result = _method_from_version(pv)
    if result:
        return result

    # 3. Legacy heuristic — scan sample request body text
    input_section = manifest.get("input_output", {}).get("input", {})
    candidates = []
    try:
        candidates.append(
            input_section.get("sample_request", {})
            .get("request_body", {})
            .get("message", "")
        )
    except (AttributeError, TypeError):
        pass
    try:
        candidates.append(
            input_section.get("input_prompt", {})
            .get("chat_test", {})
            .get("request_body", {})
            .get("message", "")
        )
    except (AttributeError, TypeError):
        pass

    message_str = " ".join(c for c in candidates if isinstance(c, str))
    if "message/send" in message_str:
        return "message/send"
    if "tasks/send" in message_str:
        return "tasks/send"

    # 4. Default
    return "tasks/send"


def _build_input_schema(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build input_schema from manifest input_parameters.

    Captures the full parameter definition including optional enrichment fields
    (``pattern``, ``min``, ``max``, ``schema``) when present in the manifest.
    """
    input_params = (
        manifest.get("input_output", {})
        .get("input", {})
        .get("input_parameters", {})
    )
    schema = {}

    def _build_entry(param: Dict[str, Any], required: bool) -> Dict[str, Any]:
        entry: Dict[str, Any] = {
            "type": param.get("type", "string").lower(),
            "required": required,
            "description": param.get("description", ""),
        }
        # Include default only when present and non-null.
        if param.get("default") and param["default"] != "null":
            entry["default"] = param["default"]
        # Include enrichment fields when present and meaningful.
        if param.get("pattern") and param["pattern"] != "NA":
            entry["pattern"] = param["pattern"]
        if param.get("schema") and param["schema"] != "NA":
            entry["schema"] = param["schema"]
        if param.get("min") not in (None, 0, "0", ""):
            entry["min"] = param["min"]
        if param.get("max") not in (None, 0, "0", ""):
            entry["max"] = param["max"]
        return entry

    for param in input_params.get("required", []):
        schema[param["name"]] = _build_entry(param, required=True)
    for param in input_params.get("optional", []):
        schema[param["name"]] = _build_entry(param, required=False)
    return schema


def _build_output_schema(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build output_schema from manifest output definition.

    Preserves the top-level ``type`` and ``required`` array from the manifest
    when present, in addition to the per-property type and description.
    """
    output_def = (
        manifest.get("input_output", {})
        .get("output", {})
        .get("output_schema", {})
    )
    properties = output_def.get("properties", {})
    schema: Dict[str, Any] = {}

    # Top-level schema type (e.g. "object") when specified and non-empty.
    top_type = output_def.get("type", "")
    if top_type:
        schema["type"] = top_type

    # Required output fields list when present.
    required_fields = output_def.get("required")
    if required_fields:
        schema["required"] = required_fields

    # Per-property definitions.
    for key, value in properties.items():
        schema[key] = {
            "type": value.get("type", "object"),
            "description": value.get("description", ""),
        }
    return schema


def _map_auth_type(auth_type: str) -> str:
    """Map a marketplace authType to the runtime auth type identifier."""
    normalized = (auth_type or "").strip().lower()
    mapping = {
        "oauth": "jwt",
        "oauth2": "jwt",
        "bearertoken": "jwt",
        "bearer_token": "jwt",
        "bearer": "jwt",
        "jwt": "jwt",
        "apikey": "api_key",
        "api_key": "api_key",
    }
    return mapping.get(normalized, normalized or "none")


def _get_agent_as_a2a(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Return the agentAsA2A block from the manifest's agentcarddetails."""
    card_details = manifest.get("agentcarddetails") or {}
    return card_details.get("agentAsA2A", {}) or {}


def _build_runtime(manifest: Dict[str, Any], fetched_agent_card: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build runtime configuration from agentdetails and input/output sections."""
    agent_details = manifest.get("agentdetails", {})
    raw_url = (agent_details.get("url") or "").rstrip("/")
    http_method = (agent_details.get("method") or "POST").upper()

    # Split URL at last "/" to separate base_url from execute path.
    # e.g. "https://host/o2c-a2a/api/a2a/analyze_customer_sentiment"
    #   -> base_url = "https://host/o2c-a2a/api/a2a"
    #   -> execute_path = "/analyze_customer_sentiment"
    # This avoids 307 redirects when using "/" as the execute path.
    parsed = urlparse(raw_url)
    url_path = parsed.path.rstrip("/")
    if url_path and "/" in url_path[1:]:  # has at least 2 path segments
        last_slash = url_path.rfind("/")
        base_path = url_path[:last_slash]
        execute_path = url_path[last_slash:]  # includes leading /
        base_url = f"{parsed.scheme}://{parsed.netloc}{base_path}"
    else:
        base_url = raw_url
        execute_path = "/"

    # Determine A2A method — fetched agent card protocolVersion takes priority.
    a2a_method = _detect_a2a_method(manifest, fetched_agent_card)

    # Prefer the explicit marketplace agent-card url for the card path.
    card_url = (
        _get_agent_as_a2a(manifest)
        .get("server", {})
        .get("agent_card_path_url", "")
    )
    if card_url:
        agent_card_path = urlparse(card_url).path or "/.well-known/agent-card.json"
    elif a2a_method == "message/send":
        # Agent card lives under the agent's own path
        agent_card_path = f"{execute_path}/.well-known/agent-card.json"
    else:
        agent_card_path = "/agent-card"

    # New template carries no per-endpoint timeout; use a sane default.
    read_timeout = 120

    # Runtime auth carries only the (non-secret) type and any static headers.
    # Resolved credentials are intentionally NOT persisted here.
    auth_section = (
        _get_agent_as_a2a(manifest)
        .get("server", {})
        .get("authentication", {})
    )
    auth_block = {"type": _map_auth_type(manifest.get("authType", ""))}

    # Build static headers (auth token is resolved at runtime by auth provider)
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    for key, value in (auth_section.get("headers") or {}).items():
        if key and value:
            headers[key] = value

    http_config = {
        "auth": auth_block,
        "headers": headers,
        "timeout": read_timeout,
        "base_url": base_url,
        "endpoints": {
            "execute": {"path": execute_path},
            "agent_card": {"path": agent_card_path},
        },
        "http_method": http_method,
    }

    return {
        "type": "custom",
        "protocol": "a2a",
        "a2a_method": a2a_method,
        "http_config": http_config,
        "input_schema": _build_input_schema(manifest),
        "output_schema": _build_output_schema(manifest),
    }


def _build_marketplace_info(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build marketplace_info metadata from the new template fields."""
    return {
        "contribution_id": manifest.get("contributionId", ""),
        "contribution_type": manifest.get("contributionType", ""),
        "publisher": manifest.get("publisher", ""),
        "asset_type": manifest.get("assetType", ""),
        "a2a_compliant": manifest.get("a2acompliant", False),
        "agent_as_mcp": manifest.get("agentasMCP", False),
        "has_ui": manifest.get("hasUI", False),
        "active": manifest.get("active", True),
        "auth_type": manifest.get("authType", ""),
        "integration": manifest.get("integration", []),
    }


async def _get_marketplace_access_token(subject_token: str) -> str:
    """Exchange the caller token for a marketplace-scoped access token.

    Uses the existing Keycloak OBO token exchange (RFC 8693) with the
    marketplace audience configured via MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE.
    """
    if not subject_token:
        raise ValueError(
            "Cannot fetch marketplace secret: caller access token is missing."
        )

    loop = asyncio.get_event_loop()
    token = await loop.run_in_executor(
        None,
        lambda: exchange_token(subject_token, MARKETPLACE_TOKEN_EXCHANGE_AUDIENCE),
    )
    if not token:
        raise ValueError("Marketplace token exchange returned an empty token.")
    return token


async def _fetch_secret_details(
    contribution_id: str, subject_token: str
) -> Dict[str, Any]:
    """Fetch the agent's secret details from the Marketplace GraphQL API.

    Returns the parsed secret dict. The shape depends on the auth type:
      - JWT / Bearer Token / API Key -> {"token": "..."}
      - OAuth -> {"client_id", "client_secret", "token_endpoint", "client_scope"}
    """
    if not MARKETPLACE_API_URL:
        raise ValueError(
            "MARKETPLACE_API_URL is not configured; cannot fetch agent secret."
        )

    if not _UUID_RE.match(contribution_id or ""):
        raise ValueError("contributionId must be a valid UUID to fetch secret details.")

    access_token = await _get_marketplace_access_token(subject_token)

    # contribution_id is validated as a UUID above, safe to inline.
    query = (
        "query FetchSecretDetails { fetchSecretDetails(contributionId: "
        f'"{contribution_id}") {{ success message data }} }}'
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            MARKETPLACE_API_URL,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}",
            },
            json={"query": query},
        )
    response.raise_for_status()

    body = response.json()
    if body.get("errors"):
        raise ValueError(f"Marketplace secret API returned errors: {body['errors']}")

    node = (body.get("data") or {}).get("fetchSecretDetails") or {}
    if not node.get("success"):
        raise ValueError(
            f"fetchSecretDetails failed: {node.get('message', 'unknown error')}"
        )

    data_str = node.get("data")
    if isinstance(data_str, str):
        secret = json.loads(data_str)
    elif isinstance(data_str, dict):
        secret = data_str
    else:
        raise ValueError("fetchSecretDetails returned no secret data.")
    return secret


async def _fetch_oauth_token_inline(secret: Dict[str, Any]) -> str:
    """Acquire an OAuth access token via client_credentials using secret details."""
    token_endpoint = secret.get("token_endpoint", "")
    client_id = secret.get("client_id", "")
    client_secret = secret.get("client_secret", "")
    scope = secret.get("client_scope") or secret.get("scope") or ""

    if not all([token_endpoint, client_id, client_secret]):
        raise ValueError(
            "OAuth secret is missing token_endpoint/client_id/client_secret."
        )

    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    if scope:
        data["scope"] = scope

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            response = await client.post(
                token_endpoint,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        except httpx.TimeoutException as exc:
            raise ValueError(
                f"OAuth client-credentials request to {token_endpoint} timed out. "
                "Check that the token_endpoint in the Marketplace secret is reachable."
            ) from exc
        except httpx.ConnectError as exc:
            raise ValueError(
                f"OAuth client-credentials request to {token_endpoint} failed — "
                f"connection error: {exc}. "
                "Check that the token_endpoint in the Marketplace secret is correct "
                "and reachable from this environment."
            ) from exc
        except httpx.RequestError as exc:
            raise ValueError(
                f"OAuth client-credentials request to {token_endpoint} failed — "
                f"{type(exc).__name__}: {exc}."
            ) from exc

    if response.status_code >= 400:
        # Try to extract an error description from the response body for a
        # more actionable message (OAuth 2 error responses are JSON).
        error_detail = ""
        try:
            err_body = response.json()
            error_detail = err_body.get("error_description") or err_body.get("error") or ""
        except Exception:
            error_detail = response.text[:200] if response.text else ""
        raise ValueError(
            f"OAuth client-credentials exchange failed "
            f"(HTTP {response.status_code}) for token_endpoint {token_endpoint}"
            + (f": {error_detail}" if error_detail else ".")
            + " Verify the client_id and client_secret stored in the Marketplace secret."
        )

    try:
        token = response.json().get("access_token", "")
    except Exception as exc:
        raise ValueError(
            f"OAuth client-credentials response from {token_endpoint} is not valid "
            f"JSON: {exc}."
        ) from exc

    if not token:
        raise ValueError("OAuth token response did not contain an access_token.")
    return token


async def _resolve_agent_auth_token(
    manifest: Dict[str, Any], contribution_id: str, subject_token: str
) -> str:
    """Resolve the bearer token used to call the agent-card URL.

    Fetches the secret from the Marketplace API and, for OAuth, performs an
    additional client_credentials exchange against the returned token endpoint.
    """
    secret = await _fetch_secret_details(contribution_id, subject_token)
    auth_type = (manifest.get("authType") or "").strip().lower()

    if auth_type in ("oauth", "oauth2"):
        return await _fetch_oauth_token_inline(secret)

    # JWT / Bearer Token / API Key all map to a direct token.
    token = secret.get("token", "")
    if not token:
        raise ValueError(
            f"Marketplace secret for authType '{auth_type}' did not contain a token."
        )
    return token


async def _fetch_agent_card(
    manifest: Dict[str, Any], contribution_id: str, subject_token: str
) -> Dict[str, Any]:
    """Fetch the A2A agent card based on the new marketplace template.

    Behavior:
      - If agentAsA2A is not enabled -> returns {} (no card fetch).
      - If the card's authentication is disabled -> public GET (no auth).
      - Otherwise resolves an auth token via the Marketplace secret API and
        calls the explicit agent_card_path_url.

    Raises on any failure so registration can be rejected.
    """
    card_meta = _get_agent_as_a2a(manifest)
    if not card_meta.get("enabled"):
        return {}

    server = card_meta.get("server", {})
    card_url = server.get("agent_card_path_url", "")
    if not card_url:
        raise ValueError(
            "agentAsA2A.enabled is true but agent_card_path_url is missing."
        )

    # SSRF protection — only allow public http/https destinations.
    safe_card_url = _validate_and_normalize_base_url(card_url)
    _enforce_agent_card_url_allowlist(safe_card_url)

    authentication = server.get("authentication", {})
    headers = {"Accept": "application/json"}
    for key, value in (authentication.get("headers") or {}).items():
        if key and value:
            headers[key] = value

    if authentication.get("enabled"):
        if not subject_token:
            # No caller token available (e.g. KEYCLOAK_ENABLED=false in dev, or
            # the registration request carried no Authorization header).
            # Attempt a public fetch first; if the server returns 401/403 we
            # raise a clear error. This handles agents whose manifest marks
            # authentication.enabled=true but whose card endpoint is publicly
            # accessible.
            logger.warning(
                "agentAsA2A authentication.enabled=true but no caller token is "
                "available — attempting public agent card fetch from %s",
                card_url,
            )
        elif not contribution_id:
            raise ValueError(
                "contributionId is required to fetch an authenticated agent card."
            )
        else:
            token = await _resolve_agent_auth_token(
                manifest, contribution_id, subject_token
            )
            auth_type = _map_auth_type(manifest.get("authType", ""))
            if auth_type == "api_key":
                headers.setdefault("Authorization", token)
            else:
                headers["Authorization"] = f"Bearer {token}"

    try:
        async with httpx.AsyncClient(
            transport=_SSRFSafeTransport(), timeout=15.0
        ) as client:
            response = await client.get(safe_card_url, headers=headers)
    except httpx.TimeoutException as exc:
        logger.warning(
            "Agent card fetch timed out for %s — proceeding without card: %s",
            safe_card_url, exc,
        )
        return {}
    except httpx.ConnectError as exc:
        logger.warning(
            "Agent card fetch connection error for %s — proceeding without card: %s",
            safe_card_url, exc,
        )
        return {}
    except httpx.RequestError as exc:
        logger.warning(
            "Agent card fetch network error for %s — proceeding without card: %s (%s)",
            safe_card_url, type(exc).__name__, exc,
        )
        return {}

    if response.status_code in (401, 403):
        if not headers.get("Authorization"):
            raise ValueError(
                f"Agent card at {safe_card_url} requires authentication "
                f"(HTTP {response.status_code}) but no caller token was provided. "
                "Ensure the registration request includes a valid Authorization header, "
                "or set authentication.enabled=false in agentcarddetails if the "
                "card endpoint is public."
            )
        raise ValueError(
            f"Agent card at {safe_card_url} rejected the resolved auth token "
            f"(HTTP {response.status_code}). Check the agent's authType and "
            "that its secret is correctly stored in the Marketplace."
        )

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "Agent card fetch returned HTTP %s for %s — proceeding without card: %s",
            exc.response.status_code, card_url, exc,
        )
        return {}

    logger.info("Successfully fetched agent card from %s", card_url)
    return response.json()


async def _generate_skills_via_llm(
    card_skills: list, usecases: list, tenant_id: str
) -> list:
    """Generate the destination skills list via an LLM call.

    Combines the fetched agent-card skills with the manifest usecases into a
    consolidated skills array. Raises on failure so registration can be rejected.
    """
    from core.mcp_connector import MCPConnector
    from models.chat_completion import ChatCompletionRequest, ChatMessage
    from repositories.tenant_config_repository import TenantConfigRepository

    tenant_config = TenantConfigRepository().get_tenant_config(tenant_id)
    if tenant_config is None:
        raise ValueError(
            f"Tenant config not found for tenant_id '{tenant_id}'; "
            "cannot generate skills."
        )

    system_prompt = (
        "You are a skills-extraction system for an agent marketplace. "
        "You receive an agent's A2A agent-card skills and its marketplace "
        "usecases. Merge and de-duplicate them into a single, clean skills "
        "list that best describes what the agent can do. "
        "Return ONLY valid JSON with this exact structure and no prose:\n"
        '{"skills": [{"id": "kebab-case-id", "name": "Skill Name", '
        '"description": "What the skill does", "inputModes": ["text"], '
        '"outputModes": ["text"]}]}'
    )
    user_content = json.dumps(
        {"agent_card_skills": card_skills, "usecases": usecases}
    )

    request = ChatCompletionRequest(
        model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
        messages=[
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_content),
        ],
        temperature=0.0,
        max_tokens=1500,
        stream=False,
    )

    connector = MCPConnector(tenant_config=tenant_config, include_mcp_tools=False)
    response = await connector.chat_completion(request)
    if not (response and response.choices):
        raise ValueError("LLM skills generation returned an empty response.")

    raw = (response.choices[0].message.content or "").strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = raw.rstrip("`").strip()

    parsed = json.loads(raw)
    skills = parsed.get("skills", [])
    if not isinstance(skills, list):
        raise ValueError("LLM skills generation returned an invalid 'skills' value.")
    return skills


def _is_public_ip_address(ip_str: str) -> bool:
    """Return True only for globally routable IP addresses."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    return not (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_reserved
        or ip_obj.is_multicast
        or ip_obj.is_unspecified
    )


class _SSRFSafeTransport(httpx.AsyncHTTPTransport):
    """Custom async transport that re-validates the resolved IP at connection
    time to prevent DNS rebinding attacks (TOCTOU between URL validation and
    the actual HTTP request).
    """

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        port = request.url.port or (443 if request.url.scheme == "https" else 80)

        try:
            addr_info = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise httpx.ConnectError(
                f"SSRF check: cannot resolve host '{host}': {exc}",
                request=request,
            )

        if not addr_info:
            raise httpx.ConnectError(
                f"SSRF check: no addresses resolved for '{host}'",
                request=request,
            )

        for item in addr_info:
            resolved_ip = item[4][0]
            if not _is_public_ip_address(resolved_ip):
                raise httpx.ConnectError(
                    f"SSRF blocked: '{host}' resolves to a private/internal "
                    f"address '{resolved_ip}'",
                    request=request,
                )

        return await super().handle_async_request(request)


def _validate_and_normalize_base_url(base_url: str) -> str:
    """
    Validate marketplace base_url to mitigate SSRF and return normalized URL.
    Allows only http/https and public destinations.
    """
    parsed = urlparse(base_url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Invalid base_url: only http/https URLs are allowed")

    if not parsed.hostname:
        raise ValueError("Invalid base_url: hostname is required")

    # Direct IP host
    try:
        ipaddress.ip_address(parsed.hostname)
        if not _is_public_ip_address(parsed.hostname):
            raise ValueError("Invalid base_url: private or internal IP is not allowed")
    except ValueError:
        # Hostname: resolve and ensure all resolved addresses are public
        try:
            addr_info = socket.getaddrinfo(parsed.hostname, parsed.port or 443, proto=socket.IPPROTO_TCP)
        except socket.gaierror:
            raise ValueError("Invalid base_url: hostname could not be resolved")

        resolved_ips = {item[4][0] for item in addr_info}
        if not resolved_ips:
            raise ValueError("Invalid base_url: hostname could not be resolved")

        for resolved_ip in resolved_ips:
            if not _is_public_ip_address(resolved_ip):
                raise ValueError(
                    "Invalid base_url: hostname resolves to private or internal IP"
                )

    return base_url.rstrip("/")


def _get_allowed_agent_card_hosts() -> set[str]:
    """Return configured allowlisted hostnames for agent card fetches."""
    raw = os.getenv("AGENT_CARD_ALLOWED_HOSTS", "")
    return {h.strip().lower() for h in raw.split(",") if h.strip()}


def _enforce_agent_card_url_allowlist(url: str) -> None:
    """
    Enforce server-side allowlist for outbound agent-card URL hostnames.

    Exact host and subdomain-of-allowlisted-host matches are allowed.
    """
    allowed_hosts = _get_allowed_agent_card_hosts()
    if not allowed_hosts:
        raise ValueError(
            "Agent card fetch is not configured: AGENT_CARD_ALLOWED_HOSTS is empty"
        )

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("Invalid agent card URL: hostname is required")

    for allowed in allowed_hosts:
        if host == allowed or host.endswith(f".{allowed}"):
            return

    raise ValueError(
        f"Invalid agent card URL host '{host}': not in AGENT_CARD_ALLOWED_HOSTS"
    )


def _validate_marketplace_manifest(manifest: Dict[str, Any]) -> None:
    """
    Validate required fields in a marketplace manifest (new template).
    Raises ValueError with details if validation fails.
    """
    errors = []

    if not manifest.get("assetName"):
        errors.append("'assetName' is required")

    contribution_id = manifest.get("contributionId", "")
    if not contribution_id:
        errors.append("'contributionId' is required")
    elif not _UUID_RE.match(contribution_id):
        errors.append("'contributionId' must be a valid UUID")

    asset_type = manifest.get("assetType", "")
    if asset_type and asset_type not in ("Agent", "SynOps"):
        errors.append(
            f"'assetType' must be 'Agent' or 'SynOps', got '{asset_type}'"
        )

    if not manifest.get("agentdetails", {}).get("url"):
        errors.append("'agentdetails.url' is required")

    if errors:
        raise ValueError(f"Manifest validation failed: {'; '.join(errors)}")


async def transform_marketplace_manifest(
    manifest: Dict[str, Any], tenant_id: str, subject_token: str = ""
) -> AgentRegistryCreate:
    """
    Transform a SynOps marketplace manifest (new template) into
    AgentRegistryCreate format.

    Args:
        manifest: Raw SynOps manifest dict
        tenant_id: Tenant ID from the request header
        subject_token: Caller's access token, used for the marketplace token
            exchange when fetching an authenticated agent card.

    Returns:
        AgentRegistryCreate ready for DB insertion

    Raises:
        ValueError: If manifest fails validation or a required fetch step fails.
    """
    _validate_marketplace_manifest(manifest)

    agent_id = manifest.get("contributionId", "")
    asset_name = manifest.get("assetName", "")
    description = manifest.get("description", "")
    version = manifest.get("version", "1.0.0")
    is_active = bool(manifest.get("active", True))

    # Extract and validate the invocation URL (SSRF protection)
    base_url = _validate_and_normalize_base_url(
        manifest.get("agentdetails", {}).get("url", "")
    )

    # Fetch the agent card (authenticated when required). Any failure is fatal.
    agent_card = await _fetch_agent_card(manifest, agent_id, subject_token)

    # Build skills: combine agent-card skills + usecases via LLM when the card
    # has skills, otherwise fall back to a usecases-only mapping.
    usecases = manifest.get("usecases", [])
    card_skills = agent_card.get("skills") or []
    if card_skills:
        skills = await _generate_skills_via_llm(card_skills, usecases, tenant_id)
    else:
        skills = _build_skills(manifest)

    # Ensure the agent card carries the resolved skills.
    if not agent_card.get("skills") and skills:
        agent_card["skills"] = skills

    # Enrich agent_card with basic info if fetched empty
    if not agent_card.get("name"):
        agent_card["name"] = asset_name
        agent_card["description"] = description
        agent_card["version"] = version
        agent_card["url"] = base_url
        agent_card["provider"] = manifest.get("publisher", "")
        agent_card["skills"] = skills
        agent_card["capabilities"] = {
            "streaming": False,
            "pushNotifications": False,
        }

    return AgentRegistryCreate(
        agent_id=agent_id,
        tenant_id=tenant_id,
        agent_name=asset_name,
        display_name=asset_name,
        agent_type="a2a",
        provider="universal_provider",
        url=base_url,
        protocol_version="0.2.1",
        agent_card=agent_card,
        runtime=_build_runtime(manifest, fetched_agent_card=agent_card),
        skills=skills,
        supported_input_modes=["text"],
        supported_output_modes=["text"],
        description=description,
        version=version,
        tags=_build_tags(manifest),
        metadata=_build_marketplace_info(manifest),
        marketplace_info=manifest,
        status="active" if is_active else "inactive",
        enabled=is_active,
        is_active=is_active,
    )
