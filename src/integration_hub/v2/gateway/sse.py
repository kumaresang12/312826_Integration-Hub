"""SSE relay: stream ``text/event-stream`` from Anthropic or fall back to buffered bodies."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from fastapi.responses import Response, StreamingResponse

from .forwarding import filter_response_headers
from .responses import buffered_response_from_upstream, upstream_connection_error

SSE_CONTENT_TYPE = "text/event-stream"
_CONTENT_TYPE_HEADER = "content-type"
_UPSTREAM_METHOD = "POST"

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Mapping


async def relay_messages_stream(
    *,
    client: httpx.AsyncClient,
    upstream_url: str,
    payload: Mapping[str, object],
    upstream_headers: Mapping[str, str],
) -> Response:
    """Stream or buffer the upstream body, ensuring the client is closed once the body is consumed.

    Args:
        client: Async client closed eagerly for buffered responses, or via the
            streaming generator's ``finally`` block for SSE.
        upstream_url: Fully qualified Anthropic URL (path and query already resolved).
        payload: JSON body forwarded to Anthropic.
        upstream_headers: Headers produced by ``build_upstream_headers``.

    Returns:
        ``StreamingResponse`` for ``text/event-stream``, otherwise a buffered ``Response``.
        On ``httpx.HTTPError`` from the initial ``send``, returns a 502 ``JSONResponse``
        (via ``upstream_connection_error``).
    """
    request = client.build_request(
        _UPSTREAM_METHOD, upstream_url, json=payload, headers=dict(upstream_headers)
    )

    try:
        upstream_response = await client.send(request, stream=True)
    except httpx.HTTPError as exc:
        await client.aclose()
        return upstream_connection_error(exc)

    content_type = upstream_response.headers.get(_CONTENT_TYPE_HEADER, "").lower()
    if SSE_CONTENT_TYPE not in content_type:
        return await _buffer_non_sse_response(
            upstream_response=upstream_response,
            client=client,
        )

    async def stream_chunks() -> AsyncIterator[bytes]:
        try:
            if upstream_response.is_stream_consumed:
                if upstream_response.content:
                    yield upstream_response.content
                return
            async for chunk in upstream_response.aiter_raw():
                if chunk:
                    yield chunk
        finally:
            await upstream_response.aclose()
            await client.aclose()

    return StreamingResponse(
        stream_chunks(),
        status_code=upstream_response.status_code,
        headers=filter_response_headers(upstream_response.headers, stream=True),
        media_type=None,
    )


async def _buffer_non_sse_response(
    *,
    upstream_response: httpx.Response,
    client: httpx.AsyncClient,
) -> Response:
    """Fully read the body, release streams, then return a buffered downstream response.

    Args:
        upstream_response: Open streaming response from ``client.send(..., stream=True)``.
        client: Async client to close after the upstream body is consumed.
    """
    try:
        await upstream_response.aread()
    finally:
        await upstream_response.aclose()
        await client.aclose()
    return buffered_response_from_upstream(upstream_response)
