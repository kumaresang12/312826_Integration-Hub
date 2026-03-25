"""Outbound gateway package for Anthropic forwarding."""

from .forwarding import (
    ANTHROPIC_API_KEY_HEADER,
    authenticate_request,
    build_upstream_headers,
    build_upstream_url,
    filter_response_headers,
    join_path_and_query,
    rewrite_placeholder_model,
    should_stream,
)
from .responses import (
    authentication_error,
    buffered_response_from_upstream,
    invalid_request,
    upstream_connection_error,
)
from .sse import relay_messages_stream
from .upstream import AsyncClientFactory, HttpxUpstreamGateway, UpstreamGateway, UpstreamRequest

__all__ = [
    "ANTHROPIC_API_KEY_HEADER",
    "AsyncClientFactory",
    "HttpxUpstreamGateway",
    "UpstreamGateway",
    "UpstreamRequest",
    "authenticate_request",
    "authentication_error",
    "buffered_response_from_upstream",
    "build_upstream_headers",
    "build_upstream_url",
    "filter_response_headers",
    "invalid_request",
    "join_path_and_query",
    "relay_messages_stream",
    "rewrite_placeholder_model",
    "should_stream",
    "upstream_connection_error",
]
