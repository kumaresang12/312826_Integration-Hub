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
        default="AUTO",
        description=(
            "Retrieval mode. Defaults to AUTO — a profile-aware router (EM-side) "
            "that inspects the collection's store-type composition (vector-only vs "
            "vector+graph documents) and the query intent, then picks ONE cognee "
            "built-in type: RAG_COMPLETION for factual/lookup queries (covers every "
            "document) and GRAPH_COMPLETION for relational/multi-hop queries (graph "
            "reasoning). This avoids FEELING_LUCKY's failure mode where a lookup "
            "whose data lives only in a vector-only doc gets routed to the graph and "
            "finds nothing. AUTO falls back to FEELING_LUCKY when it can't decide. "
            "Override with FEELING_LUCKY, GRAPH_COMPLETION, RAG_COMPLETION, CHUNKS, "
            "INSIGHTS, etc. to force a specific mode."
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
    session_id: str | None = Field(
        default=None,
        description=(
            "Optional conversation/session id. Reuse the same id across calls "
            "to get stateful follow-up answers (Cognee short-term memory). When "
            "set, EM coerces the effective query_type to a session-aware "
            "completion type (default GRAPH_COMPLETION) so memory engages, since "
            "FEELING_LUCKY/CHUNKS do not use session history. Requires upstream "
            "caching."
        ),
    )


class SearchChunk(BaseModel):
    text: str
    score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)
    filtered: bool = Field(
        default=False,
        description="True when this chunk was removed by a retrieval-stage policy.",
    )
    filtered_reason: dict[str, Any] | None = Field(
        default=None,
        description=(
            "For filtered chunks: the rule/severity/detail/evidence "
            "(score + min_score) that caused removal."
        ),
    )


class SearchResponse(BaseModel):
    id: str
    collection: str
    query: str
    query_type: str
    resolved_query_type: str | None = Field(
        default=None,
        description=(
            "When query_type=AUTO, the concrete cognee search type AUTO resolved "
            "to (e.g. RAG_COMPLETION / GRAPH_COMPLETION / FEELING_LUCKY)."
        ),
    )
    routing_reason: dict[str, Any] | None = Field(
        default=None,
        description="AUTO routing decision detail (composition + intent + reason).",
    )
    app_id: str | None = None
    session_id: str | None = Field(
        default=None,
        description="Echoes the conversation/session id when session search was used.",
    )
    chunks: list[SearchChunk] = Field(default_factory=list)
    chunks_before_policy: int | None = Field(
        default=None,
        description="Chunk count from upstream before retrieval policy filtering.",
    )
    chunks_filtered: int = Field(
        default=0,
        description="Chunks removed by retrieval-stage policy evaluation.",
    )
    filtered_chunks: list[SearchChunk] = Field(
        default_factory=list,
        description=(
            "The chunks removed by retrieval-stage policies, with their score "
            "and the reason they were dropped (below relevance threshold, etc.)."
        ),
    )
    policy_evaluation: dict[str, Any] | None = Field(
        default=None,
        description="CPE retrieval-stage evaluation summary (when policies attached).",
    )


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

    from ..config import settings as _s

    is_auto = payload.query_type.strip().upper() == "AUTO"

    # AUTO -> profile-aware resolution to a concrete cognee built-in search type.
    effective_type = payload.query_type
    routing_reason: dict[str, Any] | None = None
    if is_auto:
        if _s.auto_search_enabled:
            from .. import retrieval

            effective_type, routing_reason = await retrieval.resolve_auto_search_type(
                name, payload.query
            )
            logger.info(
                "[SEARCH][AUTO] collection=%s query=%r resolved=%s reason=%s",
                name, (payload.query or "")[:120], effective_type, routing_reason,
            )
        else:
            effective_type = _s.auto_search_fallback_type

    # Session/conversation memory: cognee only applies session history to
    # completion search types. If a session_id is supplied but the effective
    # type is not session-aware (e.g. AUTO -> FEELING_LUCKY/CHUNKS), coerce it
    # to a session-aware completion type so memory actually engages.
    _SESSION_AWARE_TYPES = {"GRAPH_COMPLETION", "RAG_COMPLETION", "TRIPLET_COMPLETION"}
    session_routing: dict[str, Any] | None = None
    if payload.session_id and str(effective_type).strip().upper() not in _SESSION_AWARE_TYPES:
        session_routing = {
            "session_coerced_from": effective_type,
            "session_coerced_to": _s.session_search_default_type,
        }
        logger.info(
            "[SEARCH][SESSION] collection=%s session=%s coercing type %s -> %s "
            "(non session-aware)",
            name, payload.session_id, effective_type, _s.session_search_default_type,
        )
        effective_type = _s.session_search_default_type

    async def _do_search(qtype: str) -> list[dict[str, Any]]:
        return await get_upstream().search(
            dataset_name=name,
            query=payload.query,
            query_type=qtype,
            top_k=payload.top_k,
            node_name=[payload.app_id] if payload.app_id else None,
            session_id=payload.session_id,
        )

    # FEELING_LUCKY can have cognee's selector pick a brittle retriever
    # (e.g. NATURAL_LANGUAGE / CYPHER). Rather than ban those globally, we keep
    # cognee's adaptive choice and, only if it ERRORS or returns NOTHING, re-run
    # once with a robust retriever (GRAPH_COMPLETION by default).
    is_lucky = str(effective_type).strip().upper() == "FEELING_LUCKY"
    fb_type = _s.auto_search_lucky_fallback_type
    can_fallback = is_lucky and _s.auto_search_lucky_fallback_enabled
    fallback_applied: str | None = None

    try:
        chunks = await _do_search(effective_type)
    except UpstreamError as exc:
        if can_fallback:
            logger.warning(
                "[SEARCH] FEELING_LUCKY errored (HTTP %s) for collection=%s — "
                "falling back to %s", exc.status, name, fb_type,
            )
            try:
                chunks = await _do_search(fb_type)
            except UpstreamError as exc2:
                raise HTTPException(status_code=exc2.status, detail=exc2.detail) from exc2
            effective_type, fallback_applied = fb_type, "error"
        else:
            raise HTTPException(status_code=exc.status, detail=exc.detail) from exc

    if not chunks and can_fallback and fallback_applied is None:
        logger.info(
            "[SEARCH] FEELING_LUCKY returned no results for collection=%s — "
            "falling back to %s", name, fb_type,
        )
        try:
            fb_chunks = await _do_search(fb_type)
        except UpstreamError:
            fb_chunks = []
        if fb_chunks:
            chunks, effective_type, fallback_applied = fb_chunks, fb_type, "empty"

    if fallback_applied:
        routing_reason = {**(routing_reason or {}), "lucky_fallback": fallback_applied,
                          "lucky_fallback_to": fb_type}

    if session_routing:
        routing_reason = {**(routing_reason or {}), **session_routing}

    if not chunks:
        logger.info(
            "[SEARCH] empty/unrecognised result for collection=%s type=%s",
            name, effective_type,
        )

    # Surface the concrete type whenever AUTO ran OR a fallback changed it OR a
    # session coercion changed it, so the UI can show e.g.
    # "FEELING_LUCKY → GRAPH_COMPLETION".
    resolved = effective_type if (is_auto or fallback_applied or session_routing) else None

    chunks_before = len(chunks)
    policy_evaluation: dict[str, Any] | None = None
    chunks_filtered = 0
    filtered_chunks: list[dict[str, Any]] = []
    if chunks:
        from ..retrieval_policy import apply_retrieval_policies

        policy_out = await apply_retrieval_policies(
            name,
            rec,
            query=payload.query,
            chunks=chunks,
            app_id=payload.app_id,
            query_type=str(effective_type),
        )
        chunks = policy_out.chunks
        policy_evaluation = policy_out.evaluation
        chunks_filtered = policy_out.chunks_filtered
        filtered_chunks = policy_out.filtered_chunks
        if policy_out.warnings:
            routing_reason = {
                **(routing_reason or {}),
                "retrieval_policy_warnings": policy_out.warnings,
            }

    return SearchResponse(
        id=collection_id,
        collection=name,
        query=payload.query,
        query_type=payload.query_type,
        resolved_query_type=resolved,
        routing_reason=routing_reason,
        app_id=payload.app_id,
        session_id=payload.session_id,
        chunks=[SearchChunk(**c) for c in chunks],
        chunks_before_policy=chunks_before if policy_evaluation else None,
        chunks_filtered=chunks_filtered,
        filtered_chunks=[SearchChunk(**c) for c in filtered_chunks],
        policy_evaluation=policy_evaluation,
    )
