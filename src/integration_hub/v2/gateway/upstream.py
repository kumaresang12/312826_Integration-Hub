"""Transport adapters for forwarding requests to the upstream Anthropic API."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

import httpx

from .responses import buffered_response_from_upstream, upstream_connection_error
from .sse import relay_messages_stream

if TYPE_CHECKING:
    from fastapi.responses import Response

AsyncClientFactory = Callable[[httpx.Timeout], httpx.AsyncClient]
RequestPayload = dict[str, object]


@dataclass(frozen=True)
class UpstreamRequest:
    """Normalized request shape passed to the upstream gateway."""

    url: str
    headers: Mapping[str, str]
    payload: RequestPayload
    stream: bool


class UpstreamGateway(Protocol):
    """Transport boundary between request orchestration and the Anthropic HTTP API."""

    async def send(self, upstream_request: UpstreamRequest) -> Response:
        """Execute the upstream call and return a Starlette-compatible response.

        Args:
            upstream_request: URL, headers, JSON payload, and streaming flag.

        Returns:
            Buffered or streaming response, or hub error JSON for connection failures.
        """


def default_client_factory(timeout: httpx.Timeout) -> httpx.AsyncClient:
    """Construct a default async HTTP client for upstream Anthropic calls.

    Args:
        timeout: Bound on connect/read/write passed to ``httpx.AsyncClient``.

    Returns:
        A new client; callers own closing it (see ``HttpxUpstreamGateway.send``).
    """
    return httpx.AsyncClient(timeout=timeout)


class HttpxUpstreamGateway:
    """``httpx.AsyncClient`` adapter implementing the ``UpstreamGateway`` protocol."""

    def __init__(self, *, client_factory: AsyncClientFactory, timeout_seconds: float) -> None:
        """Create a gateway that builds clients from ``client_factory`` per request.

        Args:
            client_factory: Produces an ``httpx.AsyncClient`` for a given ``httpx.Timeout``.
            timeout_seconds: Upstream timeout in seconds (wrapped as ``httpx.Timeout``).
        """
        self._client_factory = client_factory
        self._timeout_seconds = timeout_seconds

    async def send(self, upstream_request: UpstreamRequest) -> Response:
        """Forward via streaming relay or buffered ``POST``, closing the client afterward.

        Args:
            upstream_request: Target URL, headers, JSON body, and streaming flag.

        Returns:
            Downstream ``Response`` (streaming, buffered, or hub JSON on connection errors).
        """
        timeout = httpx.Timeout(self._timeout_seconds)
        client = self._client_factory(timeout)

        if upstream_request.stream:
            return await relay_messages_stream(
                client=client,
                upstream_url=upstream_request.url,
                payload=upstream_request.payload,
                upstream_headers=upstream_request.headers,
            )

        try:
            upstream_response = await client.post(
                upstream_request.url,
                headers=dict(upstream_request.headers),
                json=upstream_request.payload,
            )
        except httpx.HTTPError as exc:
            return upstream_connection_error(exc)
        finally:
            await client.aclose()

        return buffered_response_from_upstream(upstream_response)
