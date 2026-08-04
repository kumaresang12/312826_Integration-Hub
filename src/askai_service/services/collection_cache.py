"""Collection catalog cache for Ask AI query routing.

Caches the Enterprise Memory collections catalog (``EMCollection``) so the
:class:`~askai_service.services.query_router.QueryRouter` does not hit the List
Collections API on every query-cache miss.

Storage layout (mirrors the ``EMCollection`` cache table):

    Redis HASH  key   = ``{key_prefix}:{tenant_id}``
                field = collection name
                value = JSON ``{"id", "name", "description", "app_ids": [...]}``

The whole hash carries a single TTL (default 7 days). A missing/empty hash means
"not cached" — the router then fetches from the API and hydrates the cache.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from askai_service.services.em_catalog_client import EmCollection

logger = logging.getLogger(__name__)

try:  # pragma: no cover - optional dependency
    import redis as _redis_mod
except Exception as exc:  # noqa: BLE001
    _redis_mod = None  # type: ignore[assignment]
    _REDIS_IMPORT_ERROR = str(exc)
else:
    _REDIS_IMPORT_ERROR = ""


class CollectionCache:
    """Best-effort Redis cache of the EM collections catalog (per tenant)."""

    def __init__(
        self,
        redis_url: str | None = None,
        key_prefix: str = "askai:emcollection",
        ttl_seconds: int = 604800,
        enabled: bool = True,
    ) -> None:
        self._key_prefix = key_prefix
        self._ttl_seconds = int(ttl_seconds)
        self._enabled = bool(enabled) and _redis_mod is not None
        self._redis_url = redis_url or os.getenv("REDIS_URL", "redis://redis:6379/0")
        self._client: Any | None = None

        if enabled and _redis_mod is None:
            logger.warning(
                "[ASKAI_ROUTER] collection cache disabled — redis unavailable: %s",
                _REDIS_IMPORT_ERROR or "unknown import error",
            )

    def _key(self, tenant_id: str) -> str:
        return f"{self._key_prefix}:{tenant_id}"

    def _redis(self) -> Any | None:
        if not self._enabled:
            return None
        if self._client is not None:
            return self._client
        try:
            self._client = _redis_mod.from_url(self._redis_url, decode_responses=True)
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] collection cache redis init failed — %r", exc)
            self._enabled = False
            return None
        return self._client

    def get(self, tenant_id: str) -> list[EmCollection] | None:
        """Return the cached catalog, or ``None`` when not cached/unavailable."""
        client = self._redis()
        if client is None:
            return None
        try:
            raw = client.hgetall(self._key(tenant_id))
        except Exception as exc:  # noqa: BLE001 — cache is best-effort
            logger.warning("[ASKAI_ROUTER] collection cache read failed — %r", exc)
            return None
        if not raw:
            return None

        collections: list[EmCollection] = []
        for field_value in raw.values():
            try:
                data = json.loads(field_value)
            except (TypeError, ValueError):
                continue
            cid = str(data.get("id") or "").strip()
            if not cid:
                continue
            app_ids = data.get("app_ids")
            collections.append(
                EmCollection(
                    id=cid,
                    name=str(data.get("name") or ""),
                    description=str(data.get("description") or ""),
                    app_ids=[str(a) for a in app_ids] if isinstance(app_ids, list) else [],
                )
            )
        if not collections:
            return None
        logger.info(
            "[ASKAI_ROUTER] collection cache hit — %d collection(s) for tenant=%s",
            len(collections),
            tenant_id,
        )
        return collections

    def set(self, tenant_id: str, collections: list[EmCollection]) -> None:
        """Hydrate the cache with the freshly fetched catalog."""
        client = self._redis()
        if client is None or not collections:
            return
        key = self._key(tenant_id)
        mapping = {
            (c.name or c.id): json.dumps(
                {
                    "id": c.id,
                    "name": c.name,
                    "description": c.description,
                    "app_ids": list(c.app_ids),
                }
            )
            for c in collections
        }
        try:
            pipe = client.pipeline()
            pipe.delete(key)
            pipe.hset(key, mapping=mapping)
            if self._ttl_seconds > 0:
                pipe.expire(key, self._ttl_seconds)
            pipe.execute()
            logger.info(
                "[ASKAI_ROUTER] collection cache hydrated — %d collection(s) "
                "for tenant=%s ttl=%ss",
                len(collections),
                tenant_id,
                self._ttl_seconds,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] collection cache write failed — %r", exc)

    def clear(self) -> int:
        """Delete all cached collection catalogs. Returns keys removed."""
        client = self._redis()
        if client is None:
            return 0
        removed = 0
        try:
            for key in client.scan_iter(match=f"{self._key_prefix}:*", count=500):
                client.delete(key)
                removed += 1
            logger.info("[ASKAI_ROUTER] collection cache cleared — %d key(s)", removed)
        except Exception as exc:  # noqa: BLE001
            logger.warning("[ASKAI_ROUTER] collection cache clear failed — %r", exc)
        return removed
