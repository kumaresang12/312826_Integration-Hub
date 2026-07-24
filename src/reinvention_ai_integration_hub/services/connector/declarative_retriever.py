"""Orchestrates a fully config-driven retrieval: auth -> request -> HTTP -> map.

A single :class:`DeclarativeRetriever` instance is held by the Context Builder
service so token caches (in :class:`~services.connector.auth_engine.AuthEngine`)
persist across calls. It serves any source that carries a declarative
``response`` descriptor, replacing hard-coded per-source retrieval branches.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import aiohttp

from models.context_builder import ContextSourceConfig, RetrievedContext
from services.connector import path_utils
from services.connector.auth_engine import AuthEngine
from services.connector.request_builder import RequestBuilder
from services.connector.response_mapper import ResponseMapper

logger = logging.getLogger(__name__)

# Cap on how much of a request/response body is logged, to keep logs readable
# and avoid dumping very large payloads.
_LOG_DUMP_LIMIT = 3000


def _safe_dump(obj: Any) -> str:
    """Compact, length-capped JSON dump for diagnostics (never raises)."""
    try:
        text = json.dumps(obj, default=str, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        text = str(obj)
    if len(text) > _LOG_DUMP_LIMIT:
        return f"{text[:_LOG_DUMP_LIMIT]}… (truncated, {len(text)} chars total)"
    return text


def _top_level(obj: Any) -> Any:
    """Describe the top-level shape of a JSON response for quick inspection."""
    if isinstance(obj, dict):
        return f"dict keys={list(obj.keys())}"
    if isinstance(obj, list):
        return f"list len={len(obj)}"
    return type(obj).__name__


class DeclarativeRetriever:
    """Config-driven single-source retrieval."""

    def __init__(self) -> None:
        self._auth = AuthEngine()
        self._request_builder = RequestBuilder()
        self._mapper = ResponseMapper()

    async def retrieve(
        self,
        source: ContextSourceConfig,
        *,
        search_query: str,
        subject_token: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        trace_id: str | None = None,
        ingestion_id: str | list[str] | None = None,
        source_id: str | None = None,
    ) -> RetrievedContext:
        em = source.enterprise_memory
        ctx = self._build_context_vars(
            source,
            search_query=search_query,
            transaction_id=transaction_id,
            product_caller=product_caller,
            trace_id=trace_id,
            ingestion_id=ingestion_id,
            source_id=source_id,
        )

        try:
            auth_headers = await self._auth.headers_for(
                source.auth, subject_token=subject_token
            )
        except Exception as exc:  # noqa: BLE001 — surface as a soft error
            logger.error("[CONNECTOR] auth failed for '%s': %s", source.name, exc)
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error=f"auth: {exc}",
            )

        req = self._request_builder.build(
            source.request,
            ctx,
            base_url=em.base_url,
            default_timeout=em.timeout,
        )
        headers = {**req["headers"], **auth_headers}

        logger.info(
            "[CONNECTOR] retrieving '%s' — %s %s (timeout=%ss)",
            source.name,
            req["method"],
            req["url"],
            req["timeout"],
        )
        logger.info(
            "[CONNECTOR] '%s' request body: %s",
            source.name,
            _safe_dump(req["body"]),
        )

        try:
            async with aiohttp.ClientSession() as session:
                async with session.request(
                    req["method"],
                    req["url"],
                    json=req["body"] if req["method"] != "GET" else None,
                    headers=headers,
                    allow_redirects=True,
                    timeout=aiohttp.ClientTimeout(total=req["timeout"]),
                ) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.error(
                            "[CONNECTOR] '%s' HTTP %d — %s",
                            source.name,
                            resp.status,
                            body[:300],
                        )
                        return RetrievedContext(
                            source_name=source.name,
                            classification_context=em.classification_context,
                            search_query=search_query,
                            error=f"HTTP {resp.status}",
                        )
                    data = await resp.json()
        except asyncio.TimeoutError:
            logger.error("[CONNECTOR] timeout retrieving '%s'", source.name)
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error="timeout",
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("[CONNECTOR] error retrieving '%s': %s", source.name, exc, exc_info=True)
            return RetrievedContext(
                source_name=source.name,
                classification_context=em.classification_context,
                search_query=search_query,
                error=str(exc),
            )

        result = self._mapper.map(
            data,
            source.response,
            source_name=source.name,
            classification_context=em.classification_context,
            search_query=search_query,
            requires_synthesis=source.requires_synthesis,
            method_one_retrieval=em.method_one_retrieval,
        )
        # Diagnostic: show the raw response shape and how many rows the
        # configured ``results_path`` actually resolved to. When a source maps
        # to 0 chunks despite HTTP 200, compare these top-level keys against
        # ``response.results_path`` in the config.
        results_path = path_utils._attr(source.response, "results_path") or "chunks"
        raw_results = path_utils.resolve_path(data, results_path)
        logger.info(
            "[CONNECTOR] '%s' response: top_level=%s, results_path=%r resolved_rows=%s",
            source.name,
            _top_level(data),
            results_path,
            len(raw_results) if isinstance(raw_results, list) else raw_results,
        )
        if not result.chunks and not result.entities:
            logger.info(
                "[CONNECTOR] '%s' raw response (truncated): %s",
                source.name,
                _safe_dump(data),
            )
        logger.info(
            "[CONNECTOR] '%s' mapped — %d chunk(s), %d entit(ies), has_llm_response=%s",
            source.name,
            len(result.chunks),
            len(result.entities),
            bool(result.llm_response),
        )
        return result

    def _build_context_vars(
        self,
        source: ContextSourceConfig,
        *,
        search_query: str,
        transaction_id: str | None,
        product_caller: str | None,
        trace_id: str | None,
        ingestion_id: str | list[str] | None,
        source_id: str | None,
    ) -> dict[str, Any]:
        """Assemble the variables available to request templates."""
        from utils.validation import (
            sanitize_product_caller,
            sanitize_trace_id,
            sanitize_transaction_id,
        )

        em = source.enterprise_memory
        return {
            "search_query": search_query,
            "base_url": em.base_url,
            "tenant_id": em.tenant_id,
            "classification_context": em.classification_context,
            "language": em.language,
            "chunk_limit": em.chunk_limit,
            "similarity_percentage": em.similarity_percentage,
            "product_caller": sanitize_product_caller(product_caller, logger=logger),
            "transaction_id": sanitize_transaction_id(transaction_id, logger=logger),
            "trace_id": sanitize_trace_id(trace_id, logger=logger),
            "ingestion_id": ingestion_id,
            "source_id": source_id,
        }

    # Exposed for reuse/testing.
    @property
    def mapper(self) -> ResponseMapper:
        return self._mapper
