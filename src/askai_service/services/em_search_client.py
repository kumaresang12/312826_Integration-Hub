"""Enterprise Memory search client for Ask AI.

Calls the EM ``GRAPH_COMPLETION`` search endpoint and normalises the response
into a small result object. Per the agreed contract, Ask AI always uses the
``results`` array and treats an empty (or missing) ``results`` as "no context",
which lets the LLM fall back to its own knowledge.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from askai_service.config import get_em_config, get_em_request_config
from askai_service.util.em_headers import build_em_headers

logger = logging.getLogger(__name__)

# Keys an EM result item may use to carry its text payload.
_TEXT_KEYS = ("text", "content", "chunk", "document", "document_text", "body", "answer")


@dataclass
class AskAiRetrieval:
    """Normalised Enterprise Memory retrieval result."""

    chunks: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def has_context(self) -> bool:
        return bool(self.chunks)

    @property
    def chunk_count(self) -> int:
        return len(self.chunks)


def _extract_text(item: Any) -> str | None:
    """Pull a text payload out of a single EM result item."""
    if isinstance(item, str):
        text = item.strip()
        return text or None
    if isinstance(item, dict):
        for key in _TEXT_KEYS:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        # Nested payload container (e.g. {"payload": {"text": ...}})
        for nested_key in ("payload", "data", "metadata"):
            nested = item.get(nested_key)
            if isinstance(nested, dict):
                text = _extract_text(nested)
                if text:
                    return text
    return None


class EnterpriseMemorySearchClient:
    """Thin async client over the EM ``GRAPH_COMPLETION`` search API."""

    def __init__(self, em_config: dict[str, Any] | None = None, request_config: dict[str, Any] | None = None) -> None:
        cfg = em_config or get_em_config()
        req = request_config or get_em_request_config()
        req_body = req.get("body", {})
        self._base_url = str(cfg.get("base_url", "")).rstrip("/")
        self._api_path = str(req.get("path", "/api/v1/search"))
        self._query_type = str(req_body.get("query_type", "GRAPH_COMPLETION"))
        self._top_k = int(req_body.get("top_k", 10))
        self._timeout = float(cfg.get("timeout", 60))

    async def search(
        self,
        query: str,
        collection_id: str,
        conversation_id: str,
        tenant_id: str,
        app_id: str | None = None,
        subject_token: str | None = None,
        trace_id: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
    ) -> AskAiRetrieval:
        """Run an EM search and return normalised chunks.

        Any error, empty result, or malformed response yields an
        :class:`AskAiRetrieval` with no chunks (``has_context is False``) so the
        caller can fall back to an LLM-only answer.
        """
        url = f"{self._base_url}{self._api_path}"
        body: dict[str, Any] = {
            "collection_id": collection_id,
            "query": query,
            "query_type": self._query_type,
            "top_k": self._top_k,
            # EM expects the conversation identifier under "session_id".
            "session_id": conversation_id or "",
        }
        # Scope the search to a nodeset only when one is known.
        if app_id:
            body["app_id"] = app_id
        headers = build_em_headers(
            tenant_id=tenant_id,
            subject_token=subject_token,
            trace_id=trace_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
        )

        logger.info(
            "[ASKAI_EM] search — collection=%s, app_id=%s, query_type=%s, top_k=%d, url=%s",
            collection_id,
            app_id or "-",
            self._query_type,
            self._top_k,
            url,
        )

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(url, json=body, headers=headers)
                if resp.status_code != 200:
                    logger.warning(
                        "[ASKAI_EM] status=%s from %s — no context (%s)",
                        resp.status_code,
                        url,
                        resp.text[:200],
                    )
                    return AskAiRetrieval()
                payload = resp.json()
        except Exception as exc:  # noqa: BLE001 — degrade gracefully to no-context
            logger.error(
                "[ASKAI_EM] search failed against %s — %r — no context",
                url,
                exc,
                exc_info=True,
            )
            return AskAiRetrieval()

        return self._parse(payload)

    @staticmethod
    def _parse(payload: Any) -> AskAiRetrieval:
        """Normalise the EM response using the ``results`` array only."""
        if not isinstance(payload, dict):
            logger.warning("[ASKAI_EM] unexpected response type: %s", type(payload).__name__)
            return AskAiRetrieval()

        # Log EM response metadata so we know how many results EM returned.
        meta = payload.get("metadata")
        if isinstance(meta, dict):
            logger.info(
                "[ASKAI_EM] response metadata — dataset=%s, result_count=%s, top_k=%s, latency_ms=%s",
                meta.get("dataset"),
                meta.get("result_count"),
                meta.get("top_k"),
                meta.get("latency_ms"),
            )

        results = payload.get("results")
        if not isinstance(results, list) or not results:
            logger.info("[ASKAI_EM] empty results — falling back to LLM-only answer")
            return AskAiRetrieval(raw=payload)

        chunks: list[str] = []
        for item in results:
            text = _extract_text(item)
            if text:
                chunks.append(text)

        logger.info("[ASKAI_EM] retrieved %d chunk(s) from results", len(chunks))
        return AskAiRetrieval(chunks=chunks, raw=payload)
