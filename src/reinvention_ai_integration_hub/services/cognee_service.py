"""Cognee HTTP client (IH-side).

The Cognee server itself lives in the sibling ``Cognee-Service/``
FastAPI app (or any other Cognee-compatible deployment). This file is
purely an HTTP client — the smallest possible adapter between IH's
``_retrieve_from_cognee`` adapter and the remote `/api/v1/*` endpoints.

Nothing here imports the Cognee SDK; IH never runs Cognee in-process.
"""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass, field
from typing import Any

import httpx

from models.context_builder import CogneeConfig

logger = logging.getLogger(__name__)


@dataclass
class CogneeChunk:
    """Minimal chunk shape consumed by the IH context-builder adapter."""

    text: str
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


class CogneeService:
    """Thin httpx wrapper around the remote Cognee Service."""

    ADD_PATH = "/api/v1/add"
    COGNIFY_PATH = "/api/v1/cognify"
    SEARCH_PATH = "/api/v1/search"
    DATASETS_PATH = "/api/v1/datasets"
    GRAPH_PATH = "/api/v1/graph"

    def __init__(self, config: CogneeConfig) -> None:
        if not config.base_url:
            raise ValueError("CogneeConfig.base_url is required.")
        self._config = config
        self._base_url = config.base_url.rstrip("/")
        self._timeout = httpx.Timeout(config.timeout)
        self._headers: dict[str, str] = {}
        if config.auth.type == "bearer":
            token = os.environ.get(config.auth.token_env, "")
            if token:
                self._headers["Authorization"] = f"Bearer {token}"

    @property
    def config(self) -> CogneeConfig:
        return self._config

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self._base_url,
            timeout=self._timeout,
            headers=self._headers,
        )

    async def list_datasets(self) -> list[dict[str, Any]]:
        """Fetch the list of datasets known to the remote Cognee-Service.

        Used by the IH ``/v1/cognee/datasets`` passthrough — letting
        clients (test-chat / canvas / scripts) verify the staging
        surface before issuing a search. Returns the upstream JSON
        verbatim so we don't have to track Cognee's DatasetDTO shape
        in this layer.
        """
        async with self._client() as client:
            resp = await client.get(self.DATASETS_PATH)
            resp.raise_for_status()
            if not _is_json(resp):
                return []
            data = resp.json()
            return data if isinstance(data, list) else []

    async def add_documents(
        self, dataset: str, files: list[tuple[str, bytes, str]]
    ) -> dict[str, Any]:
        if not files:
            return {"dataset": dataset, "files_ingested": 0}
        multipart = [
            ("data", (fname, content, ctype)) for (fname, content, ctype) in files
        ]
        async with self._client() as client:
            resp = await client.post(
                self.ADD_PATH, params={"datasetName": dataset}, files=multipart
            )
            if resp.status_code >= 400:
                body = (resp.text or "")[:800]
                logger.error(
                    "[COGNEE] add_documents failed: status=%s dataset=%s body=%s",
                    resp.status_code,
                    dataset,
                    body,
                )
                raise RuntimeError(
                    f"Cognee add failed (HTTP {resp.status_code}): {body}"
                )
            return resp.json() if _is_json(resp) else {"raw": resp.text}

    async def cognify(self, dataset: str) -> dict[str, Any]:
        async with self._client() as client:
            resp = await client.post(
                self.COGNIFY_PATH, json={"dataset_name": dataset}
            )
            if resp.status_code >= 400:
                body = (resp.text or "")[:800]
                logger.error(
                    "[COGNEE] cognify failed: status=%s dataset=%s body=%s",
                    resp.status_code,
                    dataset,
                    body,
                )
                raise RuntimeError(
                    f"Cognee cognify failed (HTTP {resp.status_code}): {body}"
                )
            return resp.json() if _is_json(resp) else {"raw": resp.text}

    async def search(
        self, dataset: str, query: str, top_k: int | None = None
    ) -> list[CogneeChunk]:
        body = {
            "dataset_name": dataset,
            "query": query,
            "query_type": self._config.search.query_type,
            "top_k": top_k or self._config.search.top_k,
        }
        async with self._client() as client:
            resp = await client.post(self.SEARCH_PATH, json=body)
            resp.raise_for_status()
            data = resp.json() if _is_json(resp) else {}
        return [
            CogneeChunk(
                text=str(c.get("text", "")).strip(),
                score=float(c.get("score") or 0.0),
                metadata=c.get("metadata") or {},
            )
            for c in (data.get("chunks") or [])
            if isinstance(c, dict) and str(c.get("text", "")).strip()
        ]

    async def get_graph_html(self, dataset: str) -> tuple[str, str]:
        """Fetch an interactive HTML visualisation of a dataset's graph.

        Thin passthrough to Cognee-Service's ``/api/v1/graph`` —
        proxy resolves the dataset name → UUID and forwards to
        cognee's native visualize endpoint. We don't reshape or
        sanitise the body here; the response is a complete HTML
        document meant to be dropped into an iframe.

        Returns ``(html_body, content_type)`` so callers can echo the
        upstream charset declaration verbatim.

        Raises:
            httpx.HTTPStatusError: on any non-2xx response (404 if the
                dataset is unknown, 502 for any other upstream failure).
        """
        async with self._client() as client:
            resp = await client.get(
                self.GRAPH_PATH, params={"dataset_name": dataset}
            )
            resp.raise_for_status()
            content_type = resp.headers.get(
                "content-type", "text/html; charset=utf-8"
            )
            return resp.text, content_type

    async def search_many(
        self, datasets: list[str], query: str, top_k: int | None = None
    ) -> list[CogneeChunk]:
        if not datasets:
            return []

        async def _one(ds: str) -> list[CogneeChunk]:
            try:
                return await self.search(ds, query, top_k)
            except Exception as exc:  # noqa: BLE001
                logger.error("[COGNEE] search failed for dataset=%s: %s", ds, exc)
                return []

        merged: list[CogneeChunk] = []
        for group in await asyncio.gather(*(_one(d) for d in datasets)):
            merged.extend(group)
        cap = top_k or self._config.search.top_k
        return merged[:cap] if len(merged) > cap else merged


def _is_json(resp: httpx.Response) -> bool:
    return "application/json" in (resp.headers.get("content-type") or "")
