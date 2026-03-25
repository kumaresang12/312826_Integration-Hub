"""HTTP forwarding helpers for Anthropic-compatible upstream requests and responses."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

ANTHROPIC_API_KEY_HEADER = "x-api-key"

STRIPPED_REQUEST_HEADERS = frozenset(
    {
        "host",
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailer",
        "transfer-encoding",
        "upgrade",
        "content-length",
        ANTHROPIC_API_KEY_HEADER,
    }
)

HOP_BY_HOP_RESPONSE_HEADERS = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailer",
        "transfer-encoding",
        "upgrade",
    }
)

CONTENT_LENGTH_HEADER = "content-length"


def authenticate_request(
    incoming_api_key: str | None,
    hub_api_key: str | None,
) -> bool:
    """Verify the incoming ``x-api-key`` matches the configured Hub API key.

    When ``hub_api_key`` is ``None`` authentication is effectively disabled
    (any request passes).

    Args:
        incoming_api_key: Value of the incoming ``x-api-key`` header, if any.
        hub_api_key: Expected Hub API key from config, or ``None`` to skip auth.

    Returns:
        ``True`` when the caller is authenticated.
    """
    if hub_api_key is None:
        return True
    if not incoming_api_key:
        return False
    return incoming_api_key.strip() == hub_api_key


def build_upstream_url(base_url: str, path: str) -> str:
    """Join ``base_url`` and request path (and optional ``?query``) with a single slash.

    Args:
        base_url: Normalized Anthropic API base (no trailing slash).
        path: Absolute path beginning with ``/``, optionally including ``?query``.

    Returns:
        Fully qualified URL with exactly one slash between base and path.
    """
    if not path.startswith("/"):
        path = f"/{path}"
    return f"{base_url.rstrip('/')}{path}"


def join_path_and_query(path: str, query: str) -> str:
    """Build the request target path, appending the query string when present.

    Args:
        path: URL path (e.g. ``/v1/messages``).
        query: Raw query string without ``?`` (e.g. ``beta=true``), or empty.

    Returns:
        ``path`` unchanged, or ``path?query`` when ``query`` is non-empty.
    """
    return f"{path}?{query}" if query else path


def build_upstream_headers(request_headers: Mapping[str, str], api_key: str) -> dict[str, str]:
    """Copy incoming headers in lowercase form, minus hop-by-hop and ``x-api-key``.

    Args:
        request_headers: Headers received from the Canvas/client request.
        api_key: Resolved key to send upstream as ``x-api-key``.

    Returns:
        Header dict for the Anthropic request, with ``x-api-key`` set from ``api_key``.
    """
    headers: dict[str, str] = {}
    for header_name, value in request_headers.items():
        lower_name = header_name.lower()
        if lower_name not in STRIPPED_REQUEST_HEADERS:
            headers[lower_name] = value
    headers[ANTHROPIC_API_KEY_HEADER] = api_key
    return headers


def should_stream(payload: Mapping[str, object]) -> bool:
    """Return whether ``payload`` sets ``stream`` to exactly ``True`` (Anthropic SSE).

    Args:
        payload: Parsed JSON object forwarded to Anthropic.

    Returns:
        ``True`` only when the ``stream`` key is present and strictly boolean ``True``.
    """
    return payload.get("stream") is True


def rewrite_placeholder_model(
    payload: dict[str, object], placeholder_model: str, upstream_model: str
) -> None:
    """Replace configured placeholder ``model`` string with the concrete upstream model name.

    Args:
        payload: Parsed JSON object body (mutated in place when the placeholder matches).
        placeholder_model: Client-visible model name to match (case-insensitive, trimmed).
        upstream_model: Model name to send to Anthropic when the placeholder matches.
    """
    incoming_model = payload.get("model")
    if (
        isinstance(incoming_model, str)
        and incoming_model.strip().lower() == placeholder_model.lower()
    ):
        payload["model"] = upstream_model


def filter_response_headers(
    response_headers: Mapping[str, str], *, stream: bool = False
) -> dict[str, str]:
    """Remove hop-by-hop headers; for streaming responses also drop ``content-length``.

    Args:
        response_headers: Raw upstream response header mapping.
        stream: When ``True``, omit ``content-length`` so chunked streaming is valid.

    Returns:
        Header dict safe to attach to a Starlette/FastAPI response.
    """
    filtered: dict[str, str] = {}
    for header_name, value in response_headers.items():
        lower_name = header_name.lower()
        if lower_name in HOP_BY_HOP_RESPONSE_HEADERS:
            continue
        if stream and lower_name == CONTENT_LENGTH_HEADER:
            continue
        filtered[header_name] = value
    return filtered
