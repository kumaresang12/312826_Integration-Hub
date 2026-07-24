"""Declarative HTTP request construction for config-driven context sources.

Interprets a :class:`~models.context_builder.RequestConfig` plus a dict of
retrieval *context variables* into a concrete ``(method, url, headers, body,
timeout)`` tuple. Templating rules:

  - ``"{var}"`` as an entire string value → the variable's **native** type is
    substituted (so ``"chunk_limit": "{chunk_limit}"`` stays an ``int``).
  - ``"...{var}..."`` embedded in text → string interpolation.
  - Non-string literals (``true``, ``42``) pass through unchanged.
  - Nested dicts / lists are rendered recursively.
  - ``omit_if_empty`` top-level body keys are dropped when empty (e.g. an absent
    ``ingestion_id``), so optional fields simply disappear from the payload.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from services.connector import path_utils

logger = logging.getLogger(__name__)

_WHOLE_PLACEHOLDER = re.compile(r"^\{(\w+)\}$")
_EMBEDDED_PLACEHOLDER = re.compile(r"\{(\w+)\}")


class RequestBuilder:
    """Builds a concrete HTTP request from a declarative descriptor."""

    def build(
        self,
        request: Any,
        ctx: dict[str, Any],
        *,
        base_url: str,
        default_timeout: int,
    ) -> dict[str, Any]:
        method = (path_utils._attr(request, "method") or "POST").upper()
        url = self._build_url(request, ctx, base_url)

        raw_headers = path_utils._attr(request, "headers") or {}
        headers = self._render(raw_headers, ctx)
        # Header values must be strings; drop empties so we don't send blanks.
        headers = {
            k: str(v) for k, v in headers.items() if v is not None and str(v) != ""
        }

        raw_body = path_utils._attr(request, "body") or {}
        body = self._render(raw_body, ctx)
        omit = path_utils._attr(request, "omit_if_empty") or []
        if isinstance(body, dict):
            for key in omit:
                if key in body and path_utils.is_empty(body[key]):
                    body.pop(key)

        timeout = path_utils._attr(request, "timeout") or default_timeout

        return {
            "method": method,
            "url": url,
            "headers": headers,
            "body": body,
            "timeout": int(timeout),
        }

    def _build_url(self, request: Any, ctx: dict[str, Any], base_url: str) -> str:
        url_tmpl = path_utils._attr(request, "url") or ""
        path = path_utils._attr(request, "path") or ""
        if url_tmpl:
            return str(self._render(url_tmpl, ctx))
        base = (base_url or "").rstrip("/")
        rendered_path = str(self._render(path, ctx)) if path else ""
        if rendered_path and not rendered_path.startswith("/"):
            rendered_path = "/" + rendered_path
        return f"{base}{rendered_path}"

    def _render(self, value: Any, ctx: dict[str, Any]) -> Any:
        if isinstance(value, dict):
            return {k: self._render(v, ctx) for k, v in value.items()}
        if isinstance(value, list):
            return [self._render(v, ctx) for v in value]
        if isinstance(value, str):
            whole = _WHOLE_PLACEHOLDER.match(value)
            if whole:
                return ctx.get(whole.group(1))
            return _EMBEDDED_PLACEHOLDER.sub(
                lambda m: str(ctx.get(m.group(1), "")), value
            )
        return value
