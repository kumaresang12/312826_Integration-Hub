"""LLM message forwarding via cloud-deployed LiteLLM proxy.

Receives clean Anthropic-format payloads and forwards them to the LLM
provider via HTTP POST to the LiteLLM proxy's ``/v1/messages`` endpoint.
Model aliases are resolved from the litellm YAML config.
"""

from __future__ import annotations

import asyncio
import logging
from json import JSONDecodeError
from typing import TYPE_CHECKING, Any

import httpx
from fastapi.responses import JSONResponse, Response, StreamingResponse

from integration_hub.v2.reasoning.policy import apply_reasoning_policy
from integration_hub.v2.routing.router import apply_dynamic_routing

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from fastapi import Request

_log = logging.getLogger(__name__)

ANTHROPIC_API_KEY_HEADER = "x-api-key"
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
    resolved = _model_alias_map.get(raw_model)
    if resolved:
        return resolved
    if "/" not in raw_model:
        return f"anthropic/{raw_model}"
    return raw_model


async def forward_messages(
    request: Request,
    anthropic_api_key: str | None,
    auth_key: str | None,
    *,
    routing_model: str = "fast",
    marketplace_base: str = "",
    marketplace_api_key: str = "",
) -> Response:
    """Anthropic-compatible ``/v1/messages`` via litellm with reasoning policy."""
    result = await _parse_and_authenticate(request, anthropic_api_key, auth_key)
    if isinstance(result, Response):
        return result

    payload, api_key = result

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
    is_stream = body.get("stream", False)

    upstream_url = f"{marketplace_base.rstrip('/')}/v1/messages"
    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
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


async def _parse_and_authenticate(
    request: Request,
    anthropic_api_key: str | None,
    auth_key: str | None,
) -> tuple[dict[str, object], str] | Response:
    try:
        payload = await request.json()
    except JSONDecodeError:
        return JSONResponse(status_code=400, content=_INVALID_JSON)

    if not isinstance(payload, dict):
        return JSONResponse(status_code=400, content=_INVALID_PAYLOAD)

    if auth_key is not None:
        incoming = request.headers.get(ANTHROPIC_API_KEY_HEADER, "").strip()
        if incoming != auth_key:
            return JSONResponse(status_code=401, content=_MISSING_KEY)

    if not anthropic_api_key:
        return JSONResponse(status_code=401, content=_MISSING_KEY)

    return payload, anthropic_api_key


async def _stream_from_upstream(
    url: str, headers: dict[str, str], body: dict[str, Any],
) -> Response:
    """Open a streaming POST to the upstream LiteLLM proxy and relay SSE."""
    client = httpx.AsyncClient()
    try:
        req = client.build_request("POST", url, json=body, headers=headers)
        resp = await client.send(req, stream=True, timeout=httpx.Timeout(120.0))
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
