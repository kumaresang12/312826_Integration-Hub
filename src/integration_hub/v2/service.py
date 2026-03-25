"""Application use-case: validate incoming HTTP requests and forward them upstream.

Hub-owned tools (e.g. ``create_agent``) are exposed via the MCP server
mounted at ``/v2/mcp``.  Canvas discovers them through MCP tool discovery
and executes them via ``callTool`` — no server-side interception needed.
"""

from __future__ import annotations

import logging
from json import JSONDecodeError
from typing import TYPE_CHECKING

from fastapi.responses import Response

from .gateway.forwarding import (
    ANTHROPIC_API_KEY_HEADER,
    authenticate_request,
    build_upstream_headers,
    build_upstream_url,
    join_path_and_query,
    rewrite_placeholder_model,
    should_stream,
)
from .gateway.responses import authentication_error, invalid_request
from .gateway.upstream import UpstreamRequest
from .reasoning.policy import apply_reasoning_policy
from .routing.router import apply_dynamic_routing

if TYPE_CHECKING:
    from fastapi import Request

    from .config import IntegrationHubConfig
    from .gateway.upstream import RequestPayload, UpstreamGateway

_log = logging.getLogger(__name__)

_MISSING_API_KEY_MESSAGE = "Missing or invalid x-api-key"
_MISSING_MARKETPLACE_KEY_MESSAGE = "Marketplace API key not configured"
_INVALID_JSON_MESSAGE = "Request must be JSON"
_INVALID_PAYLOAD_MESSAGE = "Request JSON payload must be an object"
_MESSAGES_ROUTE = "/v1/messages"


async def forward_request(
    request: Request,
    config: IntegrationHubConfig,
    gateway: UpstreamGateway,
) -> Response:
    """Validate and normalize incoming requests before delegating transport.

    Args:
        request: Incoming FastAPI request (JSON body and headers).
        config: Frozen hub configuration (base URL, keys, model rewrite rules).
        gateway: Transport adapter that performs the upstream HTTP call.

    Returns:
        Proxied upstream ``Response`` / ``StreamingResponse``, or a hub ``JSONResponse``
        for validation and authentication failures.
    """
    upstream_request_or_error = await _build_upstream_request(request, config)
    if isinstance(upstream_request_or_error, Response):
        return upstream_request_or_error

    return await gateway.send(upstream_request_or_error)


async def _build_upstream_request(
    request: Request,
    config: IntegrationHubConfig,
) -> UpstreamRequest | Response:
    """Build ``UpstreamRequest`` or return a hub error response (JSON body / auth).

    Authenticates the caller using the Hub API key, then forwards the request
    to the Asset Marketplace using ``marketplace_api_key`` as ``x-api-key``.

    Args:
        request: Incoming request (path, query, headers, JSON body).
        config: Normalized hub configuration.

    Returns:
        A validated ``UpstreamRequest``, or an error ``Response``.
    """
    payload_or_error = await _parse_payload(request)
    if isinstance(payload_or_error, Response):
        return payload_or_error
    payload = payload_or_error
    rewrite_placeholder_model(payload, config.placeholder_model, config.upstream_model)

    incoming_api_key = request.headers.get(ANTHROPIC_API_KEY_HEADER)
    if not authenticate_request(incoming_api_key, config.hub_api_key):
        return authentication_error(_MISSING_API_KEY_MESSAGE)

    if not config.marketplace_api_key:
        return authentication_error(_MISSING_MARKETPLACE_KEY_MESSAGE)

    if request.url.path == _MESSAGES_ROUTE:
        state = apply_reasoning_policy(payload)
        await apply_dynamic_routing(
            payload,
            config.routing_model,
            state.stage,
            config.marketplace_base,
            config.marketplace_api_key,
        )

        final_tools = payload.get("tools")
        final_names = (
            sorted(str(t.get("name", "?")) for t in final_tools if isinstance(t, dict))
            if isinstance(final_tools, list)
            else []
        )
        _log.info(
            "[upstream] stage=%s | %d tools: %s",
            state.stage,
            len(final_names),
            final_names,
        )

        if state.first_prompt_mandate:
            existing = payload.get("system", "")
            payload["system"] = (
                f"{state.first_prompt_mandate}\n\n{existing}"
                if existing
                else state.first_prompt_mandate
            )

    path_with_query = join_path_and_query(request.url.path, request.url.query)
    return UpstreamRequest(
        url=build_upstream_url(config.anthropic_api_base, path_with_query),
        headers=build_upstream_headers(request.headers, config.marketplace_api_key),
        payload=payload,
        stream=should_stream(payload),
    )


async def _parse_payload(request: Request) -> RequestPayload | Response:
    """Parse the body as JSON object or return ``400 invalid_request_error``.

    Args:
        request: Request whose body must be JSON object (``dict``).

    Returns:
        Parsed payload, or ``JSONResponse`` when body is not JSON or not an object.
    """
    try:
        payload = await request.json()
    except JSONDecodeError:
        return invalid_request(_INVALID_JSON_MESSAGE)

    if not isinstance(payload, dict):
        return invalid_request(_INVALID_PAYLOAD_MESSAGE)
    return payload
