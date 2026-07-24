"""Declarative authentication engine for config-driven context sources.

Interprets an :class:`~models.context_builder.AuthConfig` into the header(s) to
attach to the outgoing retrieval request. Five generic mechanisms cover every
current source and any future one that reuses the same protocols:

  - ``none``               → no header.
  - ``token_exchange``     → Keycloak OBO exchange (reuses ``auth.keycloak``).
  - ``bearer_passthrough`` → inject the caller's subject token directly.
  - ``credential_token``   → POST credentials to a token endpoint, cache the
                             returned token until (parsed) expiry.
  - ``static_header``      → a fixed header whose value may be ``${env:VAR}``.

Credentials are read from the environment at request time (never persisted).
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any, Callable

import aiohttp

from services.connector import path_utils

logger = logging.getLogger(__name__)


class AuthEngine:
    """Resolves an ``AuthConfig`` into request headers, caching fetched tokens."""

    def __init__(self, getenv: Callable[[str], str | None] | None = None) -> None:
        self._getenv = getenv or os.getenv
        # Cache keyed by token endpoint URL → (token, epoch_expiry).
        self._token_cache: dict[str, tuple[str, float]] = {}
        self._lock = asyncio.Lock()

    async def headers_for(
        self,
        auth: Any,
        *,
        subject_token: str | None,
    ) -> dict[str, str]:
        """Return the auth header(s) to merge into the retrieval request."""
        if auth is None:
            return {}
        auth_type = (path_utils._attr(auth, "type") or "none").lower()

        if auth_type == "none":
            return {}
        if auth_type == "token_exchange":
            return self._token_exchange_headers(auth, subject_token)
        if auth_type == "bearer_passthrough":
            return self._inject(auth, subject_token or "", default_header="authorization",
                                 default_template="Bearer {token}")
        if auth_type == "static_header":
            return self._static_header(auth)
        if auth_type == "credential_token":
            token = await self._credential_token(auth)
            return self._inject(auth, token, default_header="authorization",
                                default_template="Bearer {token}")

        logger.warning("[CONNECTOR][AUTH] unknown auth type '%s' — no header", auth_type)
        return {}

    # -- token_exchange (OBO) ------------------------------------------------

    def _token_exchange_headers(self, auth: Any, subject_token: str | None) -> dict[str, str]:
        from auth.keycloak import resolve_em_token

        audience = path_utils._attr(auth, "audience")
        token = resolve_em_token(subject_token, audience)
        if not token:
            logger.warning("[CONNECTOR][AUTH] token_exchange produced no token")
            return {}
        return self._inject(auth, token, default_header="authorization",
                            default_template="Bearer {token}")

    # -- credential_token (e.g. Genwiz apiToken) -----------------------------

    async def _credential_token(self, auth: Any) -> str:
        token_url = path_utils._attr(auth, "token_url")
        if not token_url:
            raise RuntimeError("[CONNECTOR][AUTH] credential_token requires token_url")

        cached = self._token_cache.get(token_url)
        if cached and time.time() < cached[1]:
            return cached[0]

        async with self._lock:
            cached = self._token_cache.get(token_url)
            if cached and time.time() < cached[1]:
                return cached[0]
            return await self._fetch_credential_token(auth, token_url)

    async def _fetch_credential_token(self, auth: Any, token_url: str) -> str:
        method = (path_utils._attr(auth, "method") or "POST").upper()
        raw_body = path_utils._attr(auth, "body") or {}
        raw_headers = path_utils._attr(auth, "headers") or {}
        timeout = int(path_utils._attr(auth, "timeout") or 30)

        # Resolve ${env:VAR} markers in body/header values at request time.
        body = {k: path_utils.resolve_env_markers(v, self._getenv) for k, v in raw_body.items()}
        headers = {k: path_utils.resolve_env_markers(v, self._getenv) for k, v in raw_headers.items()}
        headers.setdefault("Content-Type", "application/json")

        logger.info("[CONNECTOR][AUTH] fetching credential token from %s", token_url)
        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                token_url,
                json=body if method != "GET" else None,
                headers=headers,
                allow_redirects=True,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    raise RuntimeError(
                        f"[CONNECTOR][AUTH] token endpoint HTTP {resp.status}: {text[:300]}"
                    )
                data = await resp.json()

        token = path_utils.resolve_path(data, path_utils._attr(auth, "token_path") or "token")
        if not token:
            raise RuntimeError(
                f"[CONNECTOR][AUTH] token response missing path "
                f"'{path_utils._attr(auth, 'token_path')}': {str(data)[:200]}"
            )

        expires_at = self._parse_expiry(auth, data)
        self._token_cache[token_url] = (str(token), expires_at)
        logger.info(
            "[CONNECTOR][AUTH] token cached (expires ~%s UTC)",
            datetime.fromtimestamp(expires_at, tz=timezone.utc).isoformat(),
        )
        return str(token)

    def _parse_expiry(self, auth: Any, data: dict) -> float:
        buffer_s = int(path_utils._attr(auth, "expiry_buffer_seconds") or 60)
        expiry_path = path_utils._attr(auth, "expiry_path")
        expiry_format = path_utils._attr(auth, "expiry_format")

        if not expiry_path:
            return time.time() + 3000 - buffer_s  # 50-min fallback TTL

        raw = path_utils.resolve_path(data, expiry_path)
        if raw is None:
            return time.time() + 3000 - buffer_s

        # Numeric expiry: epoch seconds or a TTL-in-seconds value.
        if isinstance(raw, (int, float)):
            val = float(raw)
            # Treat small values as a relative TTL, large ones as absolute epoch.
            base = val if val > 10_000_000 else time.time() + val
            return base - buffer_s

        if expiry_format:
            try:
                dt = datetime.strptime(str(raw), expiry_format)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.timestamp() - buffer_s
            except (ValueError, TypeError):
                logger.warning(
                    "[CONNECTOR][AUTH] could not parse expiry %r with format %r — TTL fallback",
                    raw, expiry_format,
                )
        return time.time() + 3000 - buffer_s

    # -- static header -------------------------------------------------------

    def _static_header(self, auth: Any) -> dict[str, str]:
        name = path_utils._attr(auth, "static_header_name")
        value = path_utils.resolve_env_markers(
            path_utils._attr(auth, "static_header_value") or "", self._getenv
        )
        if not name:
            return {}
        return {name: value}

    # -- shared injection helper ---------------------------------------------

    @staticmethod
    def _inject(auth: Any, token: str, *, default_header: str, default_template: str) -> dict[str, str]:
        if not token:
            return {}
        header = path_utils._attr(auth, "inject_header") or default_header
        template = path_utils._attr(auth, "inject_template") or default_template
        return {header: template.replace("{token}", token)}
