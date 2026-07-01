"""
Caller-token store (Execution Service)

Ephemeral, Redis-backed store for the caller's bearer token, keyed by
``execution_id``.

The token is needed by the Temporal activity to perform the on-behalf-of token
exchange when resolving marketplace-agent credentials at execution time. Rather
than threading the token through Temporal workflow arguments — which would
persist a live credential in durable workflow history — we stash it in Redis
with a short TTL and look it up by ``execution_id`` (which is safe to keep in
history, since it is not a secret).

Redis is preferred because the service can run with multiple replicas and
Temporal may schedule the activity on a different pod than the one that
received the originating HTTP request. A process-local fallback is also kept
for local dev when Redis is unreachable from the host (e.g. ``redis://redis``
Docker hostname while Redis is exposed on ``localhost:6379``).
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

# Reuse the same Redis instance the rest of the platform uses.
# Default to localhost for local dev; k8s/docker set REDIS_URL explicitly.
REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# TTL roughly matches a typical access-token lifetime (60 min). The token is
# only useful while the execution is in flight; it auto-expires afterwards so a
# live credential never lingers in Redis.
CALLER_TOKEN_TTL_SECONDS: int = int(os.getenv("CALLER_TOKEN_TTL_SECONDS", "3600"))

_KEY_PREFIX = "exec:caller_token:"

# Process-local fallback when Redis is unavailable or misconfigured. Works when
# the HTTP handler and Temporal worker run in the same process.
_memory_store: dict[str, str] = {}

# Lazily-initialised async Redis client (singleton).
_client: Any | None = None


def _get_client() -> Any:
    """Return a lazily-created async Redis client."""
    global _client
    if _client is None:
        import redis.asyncio as redis  # local import keeps module import light

        _client = redis.from_url(REDIS_URL, decode_responses=True)
    return _client


def _key(execution_id: str) -> str:
    return f"{_KEY_PREFIX}{execution_id}"


async def store_caller_token(
    execution_id: str, token: str, ttl_seconds: int | None = None
) -> None:
    """Store the caller token for an execution with a TTL.

    Failures are logged and swallowed: a Redis outage must not break execution
    start. Marketplace-agent steps will then fail later with a clear auth error
    unless the in-process fallback is available.
    """
    if not execution_id or not token:
        return

    key = _key(execution_id)
    _memory_store[key] = token

    try:
        client = _get_client()
        await client.set(
            key,
            token,
            ex=ttl_seconds or CALLER_TOKEN_TTL_SECONDS,
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning(
            "Failed to store caller token in Redis for execution %s (%s); "
            "using in-process fallback for this worker. "
            "Set REDIS_URL=redis://localhost:6379/0 for local Docker Redis.",
            execution_id,
            exc,
        )


async def get_caller_token(execution_id: str) -> str | None:
    """Return the stored caller token for an execution, or None if absent/expired."""
    if not execution_id:
        return None

    key = _key(execution_id)
    if key in _memory_store:
        return _memory_store[key]

    try:
        client = _get_client()
        token = await client.get(key)
        if token:
            _memory_store[key] = token
        return token
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning(
            "Failed to fetch caller token from Redis for execution %s (%s); "
            "checking in-process fallback. "
            "Set REDIS_URL=redis://localhost:6379/0 for local Docker Redis.",
            execution_id,
            exc,
        )
        return _memory_store.get(key)


async def delete_caller_token(execution_id: str) -> None:
    """Best-effort delete of the stored caller token (TTL also expires it)."""
    if not execution_id:
        return

    key = _key(execution_id)
    _memory_store.pop(key, None)

    try:
        client = _get_client()
        await client.delete(key)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning(
            "Failed to delete caller token from Redis for execution %s: %s",
            execution_id,
            exc,
        )
