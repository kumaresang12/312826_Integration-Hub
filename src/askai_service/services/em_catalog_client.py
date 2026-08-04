"""Enterprise Memory catalog client for Ask AI query routing.

Lists the collections exposed by Enterprise Memory so the
:class:`~askai_service.services.query_router.QueryRouter` can auto-resolve which
``collection_id`` (and optional ``app_id``) to search when the caller does not
supply them.

A single authenticated ``GET`` call powers discovery:

  * ``GET /api/v1/collections`` → ``[{id, name, description, status,
    cognify_status, app_ids: [...], ...}, ...]``

The apps/nodesets of a collection arrive inline via the ``app_ids`` field, so no
separate nodesets endpoint is needed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from askai_service.config import get_em_config, get_query_router_config
from askai_service.util.em_headers import build_em_headers

logger = logging.getLogger(__name__)


@dataclass
class EmCollection:
    """A single Enterprise Memory collection candidate.

    ``app_ids`` are the nodesets/apps defined within the collection. They are
    returned inline by the List Collections API (``"app_ids": [...]``), so no
    separate nodesets lookup is required.
    """

    id: str
    name: str = ""
    description: str = ""
    status: str = ""
    cognify_status: str = ""
    app_ids: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)


class EnterpriseMemoryCatalogClient:
    """Async client for the EM collections discovery endpoint."""

    def __init__(
        self,
        em_config: dict[str, Any] | None = None,
        router_config: dict[str, Any] | None = None,
    ) -> None:
        cfg = em_config or get_em_config()
        router = router_config or get_query_router_config()
        self._base_url = str(cfg.get("base_url", "")).rstrip("/")
        self._timeout = float(cfg.get("timeout", 60))
        self._collections_path = str(
            router.get("collections_path", "/api/v1/collections")
        )
        collection_filter = router.get("collection_filter", {}) or {}
        self._require_status = str(
            collection_filter.get("require_status", "") or ""
        ).strip().lower()
        self._require_cognify_status = str(
            collection_filter.get("require_cognify_status", "") or ""
        ).strip().lower()

    async def _get(
        self,
        path: str,
        tenant_id: str,
        subject_token: str | None,
        trace_id: str | None,
        transaction_id: str | None,
        product_caller: str | None,
    ) -> Any | None:
        url = f"{self._base_url}{path}"
        headers = build_em_headers(
            tenant_id=tenant_id,
            subject_token=subject_token,
            trace_id=trace_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
        )
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    logger.warning(
                        "[ASKAI_EM] catalog GET status=%s from %s (%s)",
                        resp.status_code,
                        url,
                        resp.text[:200],
                    )
                    return None
                return resp.json()
        except Exception as exc:  # noqa: BLE001 — degrade gracefully
            logger.error(
                "[ASKAI_EM] catalog GET failed against %s — %r", url, exc, exc_info=True
            )
            return None

    async def list_collections(
        self,
        tenant_id: str,
        subject_token: str | None = None,
        trace_id: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
    ) -> list[EmCollection]:
        """Return usable collections (filtered by status/cognify_status)."""
        payload = await self._get(
            self._collections_path,
            tenant_id,
            subject_token,
            trace_id,
            transaction_id,
            product_caller,
        )
        items = self._as_list(payload, "collections")
        collections: list[EmCollection] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            cid = str(item.get("id") or item.get("collection_id") or "").strip()
            if not cid:
                continue
            collection = EmCollection(
                id=cid,
                name=str(item.get("name") or ""),
                description=str(item.get("description") or ""),
                status=str(item.get("status") or "").strip().lower(),
                cognify_status=str(item.get("cognify_status") or "").strip().lower(),
                app_ids=self._parse_app_ids(item.get("app_ids")),
                raw=item,
            )
            if not self._passes_filter(collection):
                continue
            collections.append(collection)

        logger.info(
            "[ASKAI_ROUTER] %d usable collection(s) after filtering", len(collections)
        )
        return collections

    def _passes_filter(self, collection: EmCollection) -> bool:
        if self._require_status and collection.status != self._require_status:
            return False
        if (
            self._require_cognify_status
            and collection.cognify_status != self._require_cognify_status
        ):
            return False
        return True

    @staticmethod
    def _as_list(payload: Any, list_key: str) -> list[Any]:
        """Coerce an EM catalog response into a list of items."""
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            nested = payload.get(list_key)
            if isinstance(nested, list):
                return nested
        return []

    @staticmethod
    def _parse_app_ids(value: Any) -> list[str]:
        """Normalise the inline ``app_ids`` field into a clean list of strings."""
        if not isinstance(value, list):
            return []
        app_ids: list[str] = []
        for entry in value:
            if isinstance(entry, str):
                name = entry.strip()
            elif isinstance(entry, dict):
                name = str(entry.get("app_id") or entry.get("name") or "").strip()
            else:
                name = ""
            if name and name not in app_ids:
                app_ids.append(name)
        return app_ids
