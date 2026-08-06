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

from Common_Utility.reinvention_ai_auth_shim.keycloak import TOKEN_EXCHANGE_AUDIENCES, exchange_token
from models.agent_registry import AgentRegistryCreate

logger = logging.getLogger(__name__)

# Marketplace API used to resolve agent secrets for authenticated agent-card fetch.
MARKETPLACE_API_URL: str = os.getenv("MARKETPLACE_API_URL", "")
MARKETPLACE_API_TIMEOUT: float = float(
    os.getenv("MARKETPLACE_API_TIMEOUT", "30")
)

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


def _is_streaming_agent_card(agent_card: Optional[Dict[str, Any]]) -> bool:
    """Return True when the agent card declares streaming support."""
    if not agent_card:
        return False
    caps = agent_card.get("capabilities") or {}
    if isinstance(caps, dict) and caps.get("streaming") is True:
        return True
    return False


def _detect_a2a_method(manifest: Dict[str, Any], fetched_agent_card: Optional[Dict[str, Any]] = None) -> str:
    """Detect the A2A JSON-RPC method to use for this agent.

    Agent card is used only for streaming (``message/stream``). All other
    method selection comes from the marketplace template, with the agent card
    ``protocolVersion`` as a last-resort fallback.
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

    # 1. Streaming comes from the agent card only.
    if _is_streaming_agent_card(fetched_agent_card):
        return "message/stream"

    # 2. Marketplace template declared protocol version.
    a2a_meta = _get_agent_as_a2a(manifest)
    pv = a2a_meta.get("protocolVersion") or a2a_meta.get("protocol_version") or ""
    result = _method_from_version(pv)
    if result:
        return result

    # 3. Legacy heuristic — scan sample request body text in the template.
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
    if "message/stream" in message_str:
        return "message/stream"
    if "message/send" in message_str:
        return "message/send"
    if "tasks/send" in message_str:
        return "tasks/send"

    # 4. Agent card protocolVersion — fallback when template has no signal.
    if fetched_agent_card:
        pv = fetched_agent_card.get("protocolVersion") or fetched_agent_card.get(
            "protocol_version"
        ) or ""
        result = _method_from_version(pv)
        if result:
            return result

    # 5. Default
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
        entry: Dict[str, Any] = {
            "type": value.get("type", "object"),
            "description": value.get("description", ""),
        }
        if "display" in value:
            entry["display"] = value["display"]
        schema[key] = entry

    return _apply_output_display_flags(schema)


_OUTPUT_SCHEMA_RESERVED_KEYS = frozenset({"type", "required"})


def _apply_output_display_flags(schema: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure output schema fields are marked ``display: true`` for user surfacing."""
    if not schema:
        return schema

    for field_name, field_spec in schema.items():
        if field_name in _OUTPUT_SCHEMA_RESERVED_KEYS:
            continue
        if not isinstance(field_spec, dict):
            continue
        if "type" not in field_spec:
            continue
        if "display" not in field_spec:
            field_spec["display"] = True

    return schema


def _map_auth_type(auth_type: str) -> str:
    """Normalize marketplace authType for runtime storage (template-first).

    Preserves ``oauth`` / ``oauth2`` as declared in the marketplace template.
    Only normalizes common aliases (e.g. ``apikey`` → ``api_key``).
    """
    normalized = (auth_type or "").strip().lower()
    aliases = {
        "bearertoken": "jwt",
        "bearer_token": "jwt",
        "bearer": "jwt",
        "apikey": "api_key",
    }
    return aliases.get(normalized, normalized or "none")


def _get_agent_as_a2a(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Return the agentAsA2A block from the manifest's agentcarddetails."""
    card_details = manifest.get("agentcarddetails") or {}
    return card_details.get("agentAsA2A", {}) or {}


def _resolve_manifest_url(
    manifest: Dict[str, Any], agent_card: Optional[Dict[str, Any]] = None
) -> str:
    """Resolve the agent invocation URL — template first, agent card fallback."""
    raw_url = (manifest.get("agentdetails", {}) or {}).get("url") or ""
    if not raw_url and agent_card:
        raw_url = agent_card.get("url") or ""
    return raw_url.rstrip("/")


def _resolve_manifest_http_method(
    manifest: Dict[str, Any], agent_card: Optional[Dict[str, Any]] = None
) -> str:
    """Resolve HTTP method — template first, default POST."""
    method = (manifest.get("agentdetails", {}) or {}).get("method")
    if method:
        return str(method).upper()
    preferred = (agent_card or {}).get("preferredTransport")
    if preferred and str(preferred).upper() in ("GET", "POST", "PUT", "PATCH"):
        return str(preferred).upper()
    return "POST"


def _resolve_agent_card_path(
    manifest: Dict[str, Any], agent_card: Optional[Dict[str, Any]] = None
) -> str:
    """Resolve agent-card endpoint path — template first, sensible fallback."""
    card_url = (
        _get_agent_as_a2a(manifest).get("server", {}).get("agent_card_path_url", "")
    )
    if card_url:
        return urlparse(card_url).path or "/.well-known/agent-card.json"

    if agent_card and agent_card.get("url"):
        card_base = urlparse(agent_card["url"]).path.rstrip("/")
        if card_base:
            return f"{card_base}/.well-known/agent-card.json"

    return "/.well-known/agent-card.json"


def _build_runtime(manifest: Dict[str, Any], fetched_agent_card: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build runtime configuration from the marketplace template.

    Infrastructure (URL, auth, HTTP config, method) always comes from the
    marketplace template. The agent card is not used here except as a fallback
    when a template field is missing (auth always remains template-only).

    Marketplace ``agentdetails.url`` is treated as the full invocation URL;
    the execute endpoint path is always ``/``.
    """
    base_url = _resolve_manifest_url(manifest, fetched_agent_card)
    http_method = _resolve_manifest_http_method(manifest, fetched_agent_card)
    execute_path = "/"
    agent_card_path = _resolve_agent_card_path(manifest, fetched_agent_card)
    a2a_method = _detect_a2a_method(manifest, fetched_agent_card)

    read_timeout = 120

    # Auth is template-only — never sourced from the agent card.
    auth_section = (
        _get_agent_as_a2a(manifest)
        .get("server", {})
        .get("authentication", {})
    )
    auth_block = {"type": _map_auth_type(manifest.get("authType", ""))}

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


def _parse_llm_json_response(raw: str) -> Dict[str, Any]:
    """Parse JSON from an LLM response, stripping optional markdown fences."""
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n?", "", text)
        fence_pos = text.find("```")
        if fence_pos != -1:
            text = text[:fence_pos].strip()
        else:
            text = text.rstrip("`").strip()

    brace_start = text.find("{")
    if brace_start == -1:
        raise ValueError("LLM response did not contain a JSON object.")

    depth, end = 0, brace_start
    for i, ch in enumerate(text[brace_start:], brace_start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    text = text[brace_start:end]
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("LLM response JSON root must be an object.")
    return parsed


def _append_schema_candidate(
    bucket: list, source: str, schema: Any, *, kind: str
) -> None:
    """Append a schema candidate when it looks like a JSON/object schema."""
    if not isinstance(schema, dict) or not schema:
        return
    bucket.append({"source": source, "kind": kind, "schema": schema})


def _extract_schema_hints_from_agent_card(agent_card: Dict[str, Any]) -> Dict[str, Any]:
    """Collect input/output schema hints from common agent-card layouts."""
    hints: Dict[str, Any] = {
        "input_schemas": [],
        "output_schemas": [],
        "trigger_endpoints": [],
        "streaming": None,
        "protocol_version": agent_card.get("protocolVersion")
        or agent_card.get("protocol_version"),
        "agent_url": agent_card.get("url"),
        "skill_examples": [],
    }

    caps = agent_card.get("capabilities") or {}
    if isinstance(caps, dict):
        hints["streaming"] = caps.get("streaming")
        for ext_index, ext in enumerate(caps.get("extensions") or []):
            if not isinstance(ext, dict):
                continue
            params = ext.get("params") or {}
            if not isinstance(params, dict):
                continue

            execution = params.get("execution") or {}
            if isinstance(execution, dict):
                prefix = f"capabilities.extensions[{ext_index}].params.execution"
                _append_schema_candidate(
                    hints["input_schemas"],
                    f"{prefix}.input_schema",
                    execution.get("input_schema")
                    or execution.get("inputSchema"),
                    kind="input",
                )
                _append_schema_candidate(
                    hints["output_schemas"],
                    f"{prefix}.output_schema",
                    execution.get("output_schema")
                    or execution.get("outputSchema"),
                    kind="output",
                )
                endpoint = execution.get("trigger_endpoint") or execution.get(
                    "triggerEndpoint"
                )
                if endpoint:
                    hints["trigger_endpoints"].append(endpoint)

            for task_index, task in enumerate(params.get("tasks") or []):
                if not isinstance(task, dict):
                    continue
                prefix = (
                    f"capabilities.extensions[{ext_index}]"
                    f".params.tasks[{task_index}]"
                )
                _append_schema_candidate(
                    hints["input_schemas"],
                    f"{prefix}.input_schema",
                    task.get("input_schema") or task.get("inputSchema"),
                    kind="input",
                )
                _append_schema_candidate(
                    hints["output_schemas"],
                    f"{prefix}.output_schema",
                    task.get("output_schema") or task.get("outputSchema"),
                    kind="output",
                )
                endpoint = task.get("trigger_endpoint") or task.get("triggerEndpoint")
                if endpoint:
                    hints["trigger_endpoints"].append(endpoint)

    for key in ("input_schema", "inputSchema", "input", "requestSchema"):
        _append_schema_candidate(
            hints["input_schemas"], f"agent_card.{key}", agent_card.get(key), kind="input"
        )
    for key in ("output_schema", "outputSchema", "output", "responseSchema"):
        _append_schema_candidate(
            hints["output_schemas"],
            f"agent_card.{key}",
            agent_card.get(key),
            kind="output",
        )

    for skill_index, skill in enumerate(agent_card.get("skills") or []):
        if not isinstance(skill, dict):
            continue
        for key in ("input_schema", "inputSchema"):
            _append_schema_candidate(
                hints["input_schemas"],
                f"skills[{skill_index}].{key}",
                skill.get(key),
                kind="input",
            )
        for key in ("output_schema", "outputSchema"):
            _append_schema_candidate(
                hints["output_schemas"],
                f"skills[{skill_index}].{key}",
                skill.get(key),
                kind="output",
            )
        for example in skill.get("examples") or []:
            if example:
                hints["skill_examples"].append(example)

    return hints


def _looks_like_runtime_field_schema(schema: Dict[str, Any]) -> bool:
    """True when dict is already in runtime flat field format."""
    if not schema:
        return False
    if schema.get("type") == "object" and schema.get("properties"):
        return False
    sample = next(iter(schema.values()), None)
    return isinstance(sample, dict) and "type" in sample


def _normalize_runtime_input_schema(schema: Any) -> Dict[str, Any]:
    """Convert JSON Schema or flat runtime format into runtime input_schema."""
    if not isinstance(schema, dict) or not schema:
        return {}

    if _looks_like_runtime_field_schema(schema):
        return schema

    properties = schema.get("properties") or {}
    if not properties and schema.get("type") != "object":
        return schema

    required_set = set(schema.get("required") or [])
    result: Dict[str, Any] = {}
    for name, prop in properties.items():
        if not isinstance(prop, dict):
            continue
        entry: Dict[str, Any] = {
            "type": prop.get("type", "string"),
            "required": name in required_set,
            "description": prop.get("description", ""),
        }
        if "default" in prop:
            entry["default"] = prop["default"]
        if prop.get("items"):
            entry["items"] = prop["items"]
        if prop.get("enum"):
            entry["enum"] = prop["enum"]
        result[name] = entry
    return result


def _normalize_runtime_output_schema(schema: Any) -> Dict[str, Any]:
    """Convert JSON Schema or flat runtime format into runtime output_schema."""
    if not isinstance(schema, dict) or not schema:
        return {}

    if _looks_like_runtime_field_schema(schema):
        return _apply_output_display_flags(schema)

    if schema.get("type") == "object" and schema.get("properties"):
        result: Dict[str, Any] = {}
        required_fields = schema.get("required")
        if required_fields:
            result["required"] = required_fields
        for name, prop in schema["properties"].items():
            if not isinstance(prop, dict):
                continue
            entry: Dict[str, Any] = {
                "type": prop.get("type", "object"),
                "description": prop.get("description", ""),
            }
            if "display" in prop:
                entry["display"] = prop["display"]
            result[name] = entry
        return _apply_output_display_flags(result)

    return _apply_output_display_flags(schema if isinstance(schema, dict) else {})


def _best_schema_from_hints(
    hints: Dict[str, Any], kind: str
) -> Optional[Dict[str, Any]]:
    """Return the first schema candidate of the requested kind from agent-card hints."""
    bucket = hints.get("input_schemas" if kind == "input" else "output_schemas") or []
    for item in bucket:
        schema = item.get("schema")
        if isinstance(schema, dict) and schema:
            return schema
    return None


def _finalize_runtime_config(
    llm_runtime: Dict[str, Any],
    manifest: Dict[str, Any],
    agent_card: Dict[str, Any],
) -> Dict[str, Any]:
    """Apply agent-card-derived schemas onto a template-built runtime.

    Infrastructure (URL, auth, HTTP config) always comes from the marketplace
    template via ``_build_runtime``. Only input/output schemas are taken from
    the LLM output (which derives them from the agent card). Streaming is
    applied deterministically from the agent card.
    """
    runtime = _build_runtime(manifest, fetched_agent_card=agent_card)
    hints = _extract_schema_hints_from_agent_card(agent_card)

    llm_input = (llm_runtime or {}).get("input_schema") if isinstance(llm_runtime, dict) else None
    if llm_input:
        runtime["input_schema"] = _normalize_runtime_input_schema(llm_input)
    elif runtime["input_schema"]:
        pass  # keep template input_schema
    else:
        card_input = _best_schema_from_hints(hints, "input")
        if card_input:
            runtime["input_schema"] = _normalize_runtime_input_schema(card_input)

    llm_output = (llm_runtime or {}).get("output_schema") if isinstance(llm_runtime, dict) else None
    if llm_output:
        runtime["output_schema"] = _normalize_runtime_output_schema(llm_output)
    elif runtime["output_schema"]:
        pass  # keep template output_schema
    else:
        card_output = _best_schema_from_hints(hints, "output")
        if card_output:
            runtime["output_schema"] = _normalize_runtime_output_schema(card_output)

    # Full URL in template — execute path is always root.
    runtime["http_config"]["endpoints"]["execute"]["path"] = "/"

    if _is_streaming_agent_card(agent_card):
        runtime["a2a_method"] = "message/stream"

    return runtime


def _build_marketplace_info(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build registry metadata from the marketplace template.

    ``contribution_id`` is stored for reference so execution can fetch secrets
    when runtime auth declares a type but carries no inline credentials.
    Auth type itself is stored in ``runtime.http_config.auth``.
    """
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

    async with httpx.AsyncClient(timeout=MARKETPLACE_API_TIMEOUT) as client:
        try:
            response = await client.post(
                MARKETPLACE_API_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {access_token}",
                },
                json={"query": query},
            )
        except httpx.TimeoutException as exc:
            raise ValueError(
                f"Marketplace fetchSecretDetails timed out after "
                f"{MARKETPLACE_API_TIMEOUT}s for contribution_id={contribution_id}. "
                "Check MARKETPLACE_API_URL connectivity or increase "
                "MARKETPLACE_API_TIMEOUT."
            ) from exc
        except httpx.RequestError as exc:
            raise ValueError(
                f"Marketplace fetchSecretDetails request failed for "
                f"contribution_id={contribution_id}: {exc}"
            ) from exc

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ValueError(
            f"Marketplace fetchSecretDetails failed with status "
            f"{exc.response.status_code}: {exc.response.text[:500]}"
        ) from exc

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
            try:
                token = await _resolve_agent_auth_token(
                    manifest, contribution_id, subject_token
                )
                auth_type = _map_auth_type(manifest.get("authType", ""))
                if auth_type == "api_key":
                    headers.setdefault("Authorization", token)
                else:
                    headers["Authorization"] = f"Bearer {token}"
            except ValueError as exc:
                logger.warning(
                    "Could not resolve agent auth token for %s (%s); "
                    "attempting public agent card fetch.",
                    card_url,
                    exc,
                )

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
                f"(HTTP {response.status_code}) but no auth token could be resolved. "
                "Ensure the registration request includes a valid Authorization header, "
                "MARKETPLACE_API_URL is reachable, and the agent secret is stored in "
                "the Marketplace — or set authentication.enabled=false if the card "
                "endpoint is public."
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


async def _generate_agent_config_via_llm(
    manifest: Dict[str, Any],
    agent_card: Dict[str, Any],
    base_url: str,
    tenant_id: str,
) -> Dict[str, Any]:
    """Generate skills and I/O schemas via an LLM call.

    The agent card is the source for skills and input/output schemas (and
    streaming is applied separately). All infrastructure (URL, auth, HTTP
    config) is built from the marketplace template in ``_finalize_runtime_config``.
    """
    from core.mcp_connector import MCPConnector
    from models.chat_completion import ChatCompletionRequest, ChatMessage
    from repositories.tenant_config_repository import TenantConfigRepository

    tenant_config = TenantConfigRepository().get_tenant_config(tenant_id)
    if tenant_config is None:
        raise ValueError(
            f"Tenant config not found for tenant_id '{tenant_id}'; "
            "cannot generate agent configuration."
        )

    schema_hints = _extract_schema_hints_from_agent_card(agent_card)
    manifest_input_schema = _build_input_schema(manifest)
    manifest_output_schema = _build_output_schema(manifest)

    system_prompt = (
        "You are an agent registration system for an Integration Hub marketplace. "
        "Derive ONLY skills and input/output schemas from the agent card and "
        "marketplace template. Do NOT produce URLs, auth, or HTTP configuration.\n\n"
        "Rules:\n"
        "1. Derive input_schema and output_schema primarily from the agent card "
        "(skills/examples, capabilities.extensions.params.execution, "
        "capabilities.extensions.params.tasks, top-level schema fields). "
        "Field names may vary (input_schema, inputSchema, requestSchema, etc.) "
        "— normalize to flat runtime field maps.\n"
        "2. If the agent card has no usable schema, fall back to the template "
        "manifest_input_schema / manifest_output_schema when provided.\n"
        "3. input_schema format: "
        '{\"field_name\": {\"type\": \"string|integer|boolean|array|object\", '
        '\"required\": true|false, \"description\": \"...\", \"default\": ..., '
        '\"items\": {...}}}\n'
        "4. output_schema format: "
        '{\"field_name\": {\"type\": \"...\", \"description\": \"...\", '
        '\"display\": true}} — set \"display\": true on every output field so '
        "execution can surface values back to the user. "
        "Include a top-level \"required\" array when applicable.\n"
        "5. Merge agent-card skills with template usecases for the skills list; "
        "prefer template usecase titles/descriptions when merging.\n"
        "6. Return ONLY valid JSON with this structure and no prose:\n"
        '{"skills": [{"id": "kebab-case-id", "name": "Skill Name", '
        '"description": "What the skill does", "inputModes": ["text"], '
        '"outputModes": ["text"]}], '
        '"runtime": {"input_schema": {}, "output_schema": {}}}'
    )

    user_content = json.dumps(
        {
            "agent_card": agent_card,
            "schema_hints": schema_hints,
            "marketplace_manifest": {
                "assetName": manifest.get("assetName"),
                "description": manifest.get("description"),
                "usecases": manifest.get("usecases", []),
                "input_output": manifest.get("input_output", {}),
            },
            "manifest_input_schema": manifest_input_schema,
            "manifest_output_schema": manifest_output_schema,
            "streaming_enabled": schema_hints.get("streaming"),
            "validated_base_url": base_url,
        }
    )

    request = ChatCompletionRequest(
        model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
        messages=[
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_content),
        ],
        temperature=0.0,
        max_tokens=4000,
        stream=False,
    )

    connector = MCPConnector(tenant_config=tenant_config, include_mcp_tools=False)
    response = await connector.chat_completion(request)
    if not (response and response.choices):
        raise ValueError("LLM agent configuration generation returned an empty response.")

    parsed = _parse_llm_json_response(response.choices[0].message.content or "")

    skills = parsed.get("skills", [])
    if not isinstance(skills, list):
        raise ValueError(
            "LLM agent configuration returned an invalid 'skills' value."
        )

    llm_runtime = parsed.get("runtime", {})
    if not isinstance(llm_runtime, dict):
        raise ValueError(
            "LLM agent configuration returned an invalid 'runtime' value."
        )

    runtime = _finalize_runtime_config(llm_runtime, manifest, agent_card)

    return {"skills": skills, "runtime": runtime}


async def _generate_skills_via_llm(
    card_skills: list, usecases: list, tenant_id: str
) -> list:
    """Legacy wrapper — prefer _generate_agent_config_via_llm."""
    config = await _generate_agent_config_via_llm(
        manifest={"usecases": usecases},
        agent_card={"skills": card_skills},
        base_url="",
        tenant_id=tenant_id,
    )
    return config["skills"]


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

    if "*" in allowed_hosts:
        return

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

    usecases = manifest.get("usecases", [])

    # When a live agent card was fetched, derive skills + runtime via LLM.
    if agent_card:
        generated = await _generate_agent_config_via_llm(
            manifest, agent_card, base_url, tenant_id
        )
        skills = generated["skills"]
        runtime = generated["runtime"]
    else:
        skills = _build_skills(manifest)
        runtime = _build_runtime(manifest, fetched_agent_card=agent_card)

    # Ensure the agent card carries the resolved skills.
    if not agent_card.get("skills") and skills:
        agent_card["skills"] = skills

    # Enrich stored agent card from template (template takes priority).
    if not agent_card.get("name"):
        agent_card["name"] = asset_name
    if not agent_card.get("description"):
        agent_card["description"] = description
    if not agent_card.get("version"):
        agent_card["version"] = version
    agent_card["url"] = base_url
    if not agent_card.get("provider"):
        agent_card["provider"] = manifest.get("publisher", "")
    if not agent_card.get("capabilities"):
        agent_card["capabilities"] = {
            "streaming": _is_streaming_agent_card(agent_card),
            "pushNotifications": False,
        }

    a2a_meta = _get_agent_as_a2a(manifest)
    protocol_version = (
        a2a_meta.get("protocolVersion")
        or a2a_meta.get("protocol_version")
        or manifest.get("protocolVersion")
        or agent_card.get("protocolVersion")
        or agent_card.get("protocol_version")
        or "0.2.1"
    )

    supported_input_modes = manifest.get("supportedInputModes") or agent_card.get(
        "defaultInputModes"
    ) or ["text"]
    supported_output_modes = manifest.get("supportedOutputModes") or agent_card.get(
        "defaultOutputModes"
    ) or ["text"]

    normalized_marketplace = _build_marketplace_info(manifest)

    return AgentRegistryCreate(
        agent_id=agent_id,
        tenant_id=tenant_id,
        agent_name=asset_name,
        display_name=asset_name,
        agent_type="a2a",
        provider="universal_provider",
        url=base_url,
        protocol_version=protocol_version,
        agent_card=agent_card,
        runtime=runtime,
        skills=skills,
        supported_input_modes=supported_input_modes,
        supported_output_modes=supported_output_modes,
        description=description,
        version=version,
        tags=_build_tags(manifest),
        metadata=normalized_marketplace,
        marketplace_info=manifest,
        status="active" if is_active else "inactive",
        enabled=is_active,
        is_active=is_active,
    )
