"""MCP Gateway proxy -- forwards MCP streamable HTTP to LiteLLM proxy."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import httpx
from fastapi.responses import JSONResponse, Response

if TYPE_CHECKING:
    from fastapi import Request

_log = logging.getLogger(__name__)

_MCP_UPSTREAM_ERROR = {
    "error": {
        "type": "upstream_connection_error",
        "message": "Failed to connect to LiteLLM MCP Gateway",
    }
}


async def proxy_mcp_request(
    request: Request,
    litellm_base: str,
    auth_header: str | None,
    upstream_path: str,
) -> Response:
    """Proxy an MCP streamable HTTP request to LiteLLM's MCP Gateway."""
    url = f"{litellm_base}{upstream_path}"
    headers: dict[str, str] = {}
    content_type = request.headers.get("content-type")
    if content_type:
        headers["Content-Type"] = content_type
    accept = request.headers.get("accept")
    if accept:
        headers["Accept"] = accept
    if auth_header:
        headers["Authorization"] = auth_header

    body = await request.body()

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.request(
                method=request.method,
                url=url,
                content=body,
                headers=headers,
                timeout=httpx.Timeout(60.0),
                follow_redirects=True,
            )
        except httpx.HTTPError:
            _log.exception("MCP Gateway proxy error for %s", upstream_path)
            return JSONResponse(status_code=502, content=_MCP_UPSTREAM_ERROR)

    response_headers = dict(resp.headers)
    response_headers.pop("transfer-encoding", None)
    response_headers.pop("content-encoding", None)

    return Response(
        content=resp.content,
        status_code=resp.status_code,
        headers=response_headers,
    )
