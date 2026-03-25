"""Map upstream HTTP responses and outbound errors to Starlette/FastAPI response types.

Hub-generated errors use the same JSON shape as Anthropic (``error.type`` / ``error.message``).
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

from fastapi.responses import JSONResponse, Response

from .forwarding import filter_response_headers

if TYPE_CHECKING:
    import httpx

_ERROR_OBJECT_KEY = "error"
_ERROR_TYPE_KEY = "type"
_ERROR_MESSAGE_KEY = "message"
_ERROR_INVALID_REQUEST = "invalid_request_error"
_ERROR_AUTHENTICATION = "authentication_error"
_ERROR_UPSTREAM_CONNECTION = "upstream_connection_error"


def _error_response(status: HTTPStatus, error_type: str, message: str) -> JSONResponse:
    """Build an Anthropic-shaped JSON error response."""
    return JSONResponse(
        status_code=status,
        content={
            _ERROR_OBJECT_KEY: {
                _ERROR_TYPE_KEY: error_type,
                _ERROR_MESSAGE_KEY: message,
            },
        },
    )


def invalid_request(message: str) -> JSONResponse:
    """Return HTTP 400 with Anthropic-shaped ``invalid_request_error``."""
    return _error_response(HTTPStatus.BAD_REQUEST, _ERROR_INVALID_REQUEST, message)


def authentication_error(message: str) -> JSONResponse:
    """Return HTTP 401 with Anthropic-shaped ``authentication_error``."""
    return _error_response(HTTPStatus.UNAUTHORIZED, _ERROR_AUTHENTICATION, message)


def upstream_connection_error(exc: Exception) -> JSONResponse:
    """Return HTTP 502 when the upstream connection fails before a response body is available.

    Args:
        exc: Underlying exception message is exposed in the JSON body (string form).
    """
    return _error_response(HTTPStatus.BAD_GATEWAY, _ERROR_UPSTREAM_CONNECTION, str(exc))


def buffered_response_from_upstream(upstream_response: httpx.Response) -> Response:
    """Return a buffered Starlette ``Response`` copying status, body, and safe headers.

    Args:
        upstream_response: Completed ``httpx`` response (body available via ``.content``).
    """
    return Response(
        content=upstream_response.content,
        status_code=upstream_response.status_code,
        headers=filter_response_headers(upstream_response.headers, stream=False),
    )
