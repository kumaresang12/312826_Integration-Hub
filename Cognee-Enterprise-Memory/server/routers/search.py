"""Knowledge/document search for a collection — via the upstream proxy.

Harvested from ``Cognee-Service/app/routers/search.py`` and adapted to
EM conventions: the dataset is always the collection's ``name`` (resolved
from the public ``EM-DS-NNNNNN`` id), so the caller never passes it. EM
stays a thin HTTP proxy — the actual retrieval (graph/vector/LLM) runs in
the upstream cognee server.

Endpoint (under ``/api/v1``):

* ``POST /collections/{id}/search`` — run a retrieval query over the
  collection's built dataset.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import store
from ..upstream import UpstreamError, get_upstream

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["search"])


# ── Schemas ───────────────────────────────────────────────────────────
class SearchRequest(BaseModel):
    """Body for ``POST /collections/{id}/search``.

    The dataset is the collection's name, so it is never passed here.
    """

    query: str = Field(..., min_length=1, description="The natural-language query.")
    query_type: str = Field(
        default="GRAPH_COMPLETION",
        description=(
            "Upstream cognee retrieval mode: GRAPH_COMPLETION (LLM answer over "
            "the graph), CHUNKS (raw evidence), RAG_COMPLETION, INSIGHTS, etc."
        ),
    )
    top_k: int = Field(
        default=10, ge=1, le=100, description="Max number of chunks/results to return."
    )
    app_id: str | None = Field(
        default=None,
        description=(
            "Optional NodeSet/app_id to scope the search to one app's data "
            "within this shared dataset. Omit to search the whole dataset "
            "(cross-app)."
        ),
    )


class SearchChunk(BaseModel):
    text: str
    score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    id: str
    collection: str
    query: str
    query_type: str
    app_id: str | None = None
    chunks: list[SearchChunk] = Field(default_factory=list)


async def _require_by_id(collection_id: str) -> dict[str, Any]:
    rec = await store.get_by_id(collection_id)
    if not rec:
        raise HTTPException(
            status_code=404, detail=f"collection id {collection_id!r} not found"
        )
    return rec


# ── Search ────────────────────────────────────────────────────────────
@router.post("/collections/{collection_id}/search", response_model=SearchResponse)
async def search_collection(
    collection_id: str, payload: SearchRequest
) -> SearchResponse:
    """Run a retrieval query over the collection's dataset.

    Forwards to the upstream cognee ``/search`` endpoint (scoped to the
    collection's dataset) and normalises the heterogeneous upstream
    response into a flat ``chunks`` list. Completion modes can be slow
    (an LLM call upstream); the proxy disables its per-call timeout.
    """
    rec = await _require_by_id(collection_id)
    name = rec["name"]

    try:
        chunks = await get_upstream().search(
            dataset_name=name,
            query=payload.query,
            query_type=payload.query_type,
            top_k=payload.top_k,
            node_name=[payload.app_id] if payload.app_id else None,
        )
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc

    if not chunks:
        logger.info(
            "[SEARCH] empty/unrecognised result for collection=%s type=%s",
            name, payload.query_type,
        )

    return SearchResponse(
        id=collection_id,
        collection=name,
        query=payload.query,
        query_type=payload.query_type,
        app_id=payload.app_id,
        chunks=[SearchChunk(**c) for c in chunks],
    )
