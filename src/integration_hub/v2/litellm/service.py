"""LLM message forwarding via cloud-deployed LiteLLM proxy.

Receives clean Anthropic-format payloads and forwards them to the LLM
provider via HTTP POST to the LiteLLM proxy's ``/v1/messages`` endpoint.
Model aliases are resolved from the litellm YAML config.
"""

from __future__ import annotations

import asyncio
import logging
from json import JSONDecodeError
from os import getenv
from typing import TYPE_CHECKING, Any

import httpx
from fastapi.responses import JSONResponse, Response, StreamingResponse

from integration_hub.v2.reasoning.policy import apply_reasoning_policy
from integration_hub.v2.routing.router import apply_dynamic_routing

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from fastapi import Request

_log = logging.getLogger(__name__)

SSE_CONTENT_TYPE = "text/event-stream"
SSE_EVENT_CONTENT_BLOCK_DELTA = "content_block_delta"

_ANTHROPIC_MESSAGES_PARAMS = frozenset(
    {
        "max_tokens",
        "messages",
        "model",
        "metadata",
        "stop_sequences",
        "stream",
        "system",
        "temperature",
        "thinking",
        "tool_choice",
        "tools",
        "top_k",
        "top_p",
    }
)

_INVALID_JSON = {"error": {"type": "invalid_request_error", "message": "Invalid JSON"}}
_INVALID_PAYLOAD = {"error": {"type": "invalid_request_error", "message": "Payload must be object"}}
_MISSING_KEY = {"error": {"type": "authentication_error", "message": "Missing API key"}}
_UPSTREAM_ERROR = {
    "error": {
        "type": "upstream_connection_error",
        "message": "Failed to connect to upstream",
    }
}

_UPSTREAM_MODEL_ENV = "INTEGRATION_HUB_UPSTREAM_MODEL"

_THINKING_UNSUPPORTED_MODEL_PREFIXES = (
    "claude-3-haiku",
)

#Hard output-token limits per model family (Anthropic API constraints)
_MODEL_MAX_TOKENS: dict[str, int] = {
    "claude-3-haiku": 4096,
    "us.anthropic.claude-3-haiku": 4096,
}


_model_alias_map: dict[str, str] = {}


def init_model_aliases(litellm_config: dict[str, object]) -> None:
    """Build the alias map from the ``model_list`` in litellm config."""
    _model_alias_map.clear()
    model_list = litellm_config.get("model_list")
    if not isinstance(model_list, list):
        return
    for entry in model_list:
        if not isinstance(entry, dict):
            continue
        alias = entry.get("model_name")
        params = entry.get("litellm_params")
        if isinstance(alias, str) and isinstance(params, dict):
            resolved = params.get("model")
            if isinstance(resolved, str) and resolved.strip():
                _model_alias_map[alias] = resolved.strip()
    if _model_alias_map:
        _log.info("Model aliases loaded: %s", list(_model_alias_map.keys()))


def _resolve_model(raw_model: str) -> str:
    normalized = raw_model.strip().lower()
    # Remap internal alias and any short Claude model names (e.g. canvas sends "claude-3-haiku")
    # to the configured upstream so cloud LiteLLM receives a registered model name.
    if normalized == "integration-hub" or normalized.startswith("claude-"):
        raw_model = getenv(_UPSTREAM_MODEL_ENV, "default").strip() or "default"
    # Keep aliases (e.g., default/fast) intact for LiteLLM proxy routing.
    if raw_model in _model_alias_map:
        return raw_model
    if "/" not in raw_model:
        return raw_model or "default"
    return raw_model


def _supports_thinking(model_name: str) -> bool:
    normalized = model_name.strip().lower()
    return not any(
        normalized.startswith(prefix) for prefix in _THINKING_UNSUPPORTED_MODEL_PREFIXES
    )


def _cap_max_tokens(body: dict[str, Any], model_name: str) -> None:
    normalized = model_name.strip().lower()
    for prefix, limit in _MODEL_MAX_TOKENS.items():
        if normalized.startswith(prefix):
            requested = body.get("max_tokens")
            if isinstance(requested, int) and requested > limit:
                body["max_tokens"] = limit
            return


async def forward_messages(
    request: Request,
    marketplace_api_key: str | None,
    *,
    routing_model: str = "fast",
    marketplace_base: str = "",
) -> Response:
    """Anthropic-compatible ``/v1/messages`` via litellm with reasoning policy."""
    result = await _parse_payload(request, marketplace_api_key)
    if isinstance(result, Response):
        return result

    payload = result

    state = apply_reasoning_policy(payload)
    await apply_dynamic_routing(
        payload, routing_model, state.stage, marketplace_base, marketplace_api_key
    )

    if state.first_prompt_mandate:
        existing = payload.get("system", "")
        payload["system"] = (
            f"{state.first_prompt_mandate}\n\n{existing}"
            if existing
            else state.first_prompt_mandate
        )

    model_name = str(payload.get("model", ""))
    model_name = _resolve_model(model_name)

    body: dict[str, Any] = {
        k: v for k, v in payload.items() if k in _ANTHROPIC_MESSAGES_PARAMS and k != "model"
    }
    body["model"] = model_name
    #--- Canvas compatibility fixes (uncomment when Haiku is the active model) ---
    thinking_enabled = getenv("IH_EXTENDED_THINKING_ENABLED", "true").lower() == "true"
    if "thinking" in body and (not thinking_enabled or not _supports_thinking(model_name)):
        # Drop thinking when disabled via env or model doesn't support it.
        body.pop("thinking", None)
    # Clamp max_tokens to the model's hard limit to avoid 400 errors.
    _cap_max_tokens(body, model_name)
 
    is_stream = body.get("stream", False)

    upstream_url = f"{marketplace_base.rstrip('/')}/v1/messages"
    headers: dict[str, str] = {
        "Content-Type": "application/json"
    }
    if marketplace_api_key:
        headers["Authorization"] = f"Bearer {marketplace_api_key}"

    try:
        if is_stream:
            return await _stream_from_upstream(upstream_url, headers, body)
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                upstream_url, json=body, headers=headers, timeout=120.0,
            )
        if resp.status_code >= 400:
            return Response(
                content=resp.content,
                status_code=resp.status_code,
                headers=dict(resp.headers),
            )
        return JSONResponse(content=resp.json(), status_code=resp.status_code)
    except httpx.HTTPStatusError as exc:
        return Response(
            content=exc.response.content,
            status_code=exc.response.status_code,
            headers=dict(exc.response.headers),
        )
    except Exception:
        _log.exception("Upstream forwarding failed")
        return JSONResponse(status_code=502, content=_UPSTREAM_ERROR)


async def _parse_payload(
    request: Request,
    marketplace_api_key: str | None,
) -> dict[str, object] | Response:
    try:
        payload = await request.json()
    except JSONDecodeError:
        return JSONResponse(status_code=400, content=_INVALID_JSON)

    if not isinstance(payload, dict):
        return JSONResponse(status_code=400, content=_INVALID_PAYLOAD)

    if not marketplace_api_key:
        return JSONResponse(status_code=401, content=_MISSING_KEY)

    return payload


async def _stream_from_upstream(
    url: str, headers: dict[str, str], body: dict[str, Any],
) -> Response:
    """Open a streaming POST to the upstream LiteLLM proxy and relay SSE."""
    client = httpx.AsyncClient(timeout=httpx.Timeout(120.0))
    try:
        req = client.build_request("POST", url, json=body, headers=headers)
        resp = await client.send(req, stream=True)
        if resp.status_code >= 400:
            content = await resp.aread()
            await resp.aclose()
            await client.aclose()
            return Response(
                content=content,
                status_code=resp.status_code,
                headers=dict(resp.headers),
            )
        return StreamingResponse(
            _relay_sse(resp, client),
            status_code=200,
            media_type=SSE_CONTENT_TYPE,
        )
    except Exception:
        await client.aclose()
        raise


async def _relay_sse(
    resp: httpx.Response, client: httpx.AsyncClient,
) -> AsyncIterator[bytes]:
    """Yield raw SSE bytes from an httpx streaming response, then close."""
    try:
        async for chunk in resp.aiter_bytes():
            yield chunk
    except asyncio.CancelledError:
        return
    finally:
        await resp.aclose()
        await client.aclose()
