"""Per-collection metrics API.

A read-only analytics surface that derives quality/health signals for a
collection straight from data the stack already has — the upstream
knowledge graph plus the collection's local timestamps. Nothing is
persisted and no external services are called, so every value is a live,
point-in-time computation.

Endpoints
---------
``GET /api/v1/collections/{collection_id}/metrics``
    Full metric bundle for one collection.

``GET /api/v1/metrics``
    Every collection's metrics plus an aggregate ``summary`` block
    (totals, averages, health & freshness breakdowns) for dashboards.

Formulas live in :mod:`server.metrics`; the thresholds/weights are
operator-tunable via ``EM_METRICS_*`` settings (see ``server/config.py``).

Scope note: hallucination rate, PII detections and per-document
throughput/freshness are intentionally NOT here — they require external
tooling (LLM-judge eval, a PII scanner) or per-document ingestion
timestamps that upstream cognee does not expose. Freshness below is
collection-level (age of the last successful graph build).
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import metrics as M
from .. import store
from ..config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["metrics"])


# ── Response schemas ──────────────────────────────────────────────────
class StatsOut(BaseModel):
    documents: int = 0
    chunks: int = 0
    entities: int = 0
    edges: int = 0
    nodes: int = 0


class RatiosOut(BaseModel):
    chunks_per_document: float = 0.0
    entities_per_document: float = 0.0
    edges_per_entity: float = 0.0
    graph_density: float = 0.0


class QualityComponents(BaseModel):
    extraction: float = 0.0
    connectivity: float = 0.0
    richness: float = 0.0


class QualityOut(BaseModel):
    score: float = 0.0
    components: QualityComponents = Field(default_factory=QualityComponents)


class FreshnessOut(BaseModel):
    bucket: str = M.FRESH_UNKNOWN
    age_days: float | None = None
    last_built_at: str | None = None


class BuildOut(BaseModel):
    status: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None
    error: str | None = None


class CollectionMetricsOut(BaseModel):
    id: str | None = None
    name: str
    health: str = M.HEALTH_PENDING
    trust: int = 0
    quality_index: QualityOut = Field(default_factory=QualityOut)
    stats: StatsOut = Field(default_factory=StatsOut)
    ratios: RatiosOut = Field(default_factory=RatiosOut)
    freshness: FreshnessOut = Field(default_factory=FreshnessOut)
    build: BuildOut = Field(default_factory=BuildOut)


class FreshnessBreakdown(BaseModel):
    counts: dict[str, int] = Field(default_factory=dict)
    percent: dict[str, float] = Field(default_factory=dict)


class SummaryOut(BaseModel):
    collections: int = 0
    totals: StatsOut = Field(default_factory=StatsOut)
    averages: dict[str, float] = Field(default_factory=dict)
    health_breakdown: dict[str, int] = Field(default_factory=dict)
    freshness_breakdown: FreshnessBreakdown = Field(default_factory=FreshnessBreakdown)


class MetricsListOut(BaseModel):
    summary: SummaryOut
    collections: list[CollectionMetricsOut]


# ── Helpers ───────────────────────────────────────────────────────────
def _duration_seconds(start_iso: str | None, finish_iso: str | None) -> float | None:
    start = M._parse_iso(start_iso)
    finish = M._parse_iso(finish_iso)
    if start is None or finish is None:
        return None
    delta = (finish - start).total_seconds()
    return round(delta, 2) if delta >= 0 else None


def _last_built_iso(rec: dict[str, Any]) -> str | None:
    """Timestamp of the last SUCCESSFUL build (drives freshness)."""
    if rec.get("cognify_status") == "succeeded":
        return rec.get("cognify_finished_at")
    return None


async def _stats_for(rec: dict[str, Any]) -> M.Stats:
    """Graph stats from the snapshot cached at cognify completion.

    Served from the ``cognify_stats`` column persisted by the cognify flow
    (see ``collections._run``) rather than re-reading the graph, so the metrics
    dashboard listing N collections no longer fans out N upstream ``/visualize``
    reads against the shared Neptune graph. Zeros if not built (or cognified
    before this cache existed — refreshed on its next cognify).
    """
    if rec.get("cognify_status") != "succeeded":
        return M.Stats()
    cached = rec.get("cognify_stats") or {}
    kwargs: dict[str, int] = {}
    for k in ("documents", "chunks", "entities", "edges", "nodes"):
        try:
            kwargs[k] = int(cached.get(k, 0) or 0)
        except (TypeError, ValueError):
            kwargs[k] = 0
    return M.Stats(**kwargs)


def _assemble(rec: dict[str, Any], stats: M.Stats, now: datetime) -> CollectionMetricsOut:
    status = rec.get("cognify_status")
    ratios = M.derive_ratios(stats)
    quality = M.quality_index(
        stats,
        target_chunks_per_doc=settings.metrics_target_chunks_per_doc,
        target_edges_per_entity=settings.metrics_target_edges_per_entity,
        target_entities_per_doc=settings.metrics_target_entities_per_doc,
        weights=settings.metrics_quality_weights,
    )
    fresh = M.freshness(
        _last_built_iso(rec),
        fresh_days=settings.metrics_fresh_days,
        aging_days=settings.metrics_aging_days,
        now=now,
    )
    return CollectionMetricsOut(
        id=rec.get("id"),
        name=rec["name"],
        health=M.health(status, stats),
        trust=M.trust_score(status, stats),
        quality_index=QualityOut(**quality.as_dict()),
        stats=StatsOut(**stats.as_dict()),
        ratios=RatiosOut(**ratios.as_dict()),
        freshness=FreshnessOut(**fresh.as_dict()),
        build=BuildOut(
            status=status,
            started_at=rec.get("cognify_started_at"),
            finished_at=rec.get("cognify_finished_at"),
            duration_seconds=_duration_seconds(
                rec.get("cognify_started_at"), rec.get("cognify_finished_at")
            ),
            error=rec.get("cognify_error"),
        ),
    )


def _summarise(items: list[CollectionMetricsOut]) -> SummaryOut:
    n = len(items)
    totals = StatsOut()
    health_counts: dict[str, int] = {
        M.HEALTH_ACTIVE: 0, M.HEALTH_REVIEW: 0, M.HEALTH_PENDING: 0, M.HEALTH_FAILED: 0,
    }
    fresh_counts: dict[str, int] = {
        M.FRESH: 0, M.AGING: 0, M.STALE: 0, M.FRESH_UNKNOWN: 0,
    }
    trust_sum = 0
    quality_sum = 0.0
    for it in items:
        totals.documents += it.stats.documents
        totals.chunks += it.stats.chunks
        totals.entities += it.stats.entities
        totals.edges += it.stats.edges
        totals.nodes += it.stats.nodes
        health_counts[it.health] = health_counts.get(it.health, 0) + 1
        fresh_counts[it.freshness.bucket] = fresh_counts.get(it.freshness.bucket, 0) + 1
        trust_sum += it.trust
        quality_sum += it.quality_index.score

    averages = {
        "trust": round(trust_sum / n, 1) if n else 0.0,
        "quality_index": round(quality_sum / n, 1) if n else 0.0,
    }
    fresh_percent = {
        k: (round(100.0 * v / n, 1) if n else 0.0) for k, v in fresh_counts.items()
    }
    return SummaryOut(
        collections=n,
        totals=totals,
        averages=averages,
        health_breakdown=health_counts,
        freshness_breakdown=FreshnessBreakdown(counts=fresh_counts, percent=fresh_percent),
    )


# ── Endpoints ─────────────────────────────────────────────────────────
@router.get("/collections/{collection_id}/metrics", response_model=CollectionMetricsOut)
async def collection_metrics(collection_id: str) -> CollectionMetricsOut:
    """Live metric bundle for a single collection (by ``EM-DS-NNNNNN`` id)."""
    rec = await store.get_by_id(collection_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"collection id {collection_id!r} not found")
    stats = await _stats_for(rec)
    return _assemble(rec, stats, datetime.now(timezone.utc))


@router.get("/metrics", response_model=MetricsListOut)
async def all_metrics() -> MetricsListOut:
    """Metrics for every collection plus an aggregate ``summary`` block.

    Per-collection graph fetches run concurrently, bounded by
    ``EM_METRICS_MAX_CONCURRENCY``. Upstream failures degrade to zeroed
    stats rather than failing the whole response.
    """
    records = await store.list_all()
    now = datetime.now(timezone.utc)
    sem = asyncio.Semaphore(max(1, settings.metrics_max_concurrency))

    async def _one(rec: dict[str, Any]) -> CollectionMetricsOut:
        async with sem:
            stats = await _stats_for(rec)
        return _assemble(rec, stats, now)

    items = await asyncio.gather(*[_one(r) for r in records]) if records else []
    return MetricsListOut(summary=_summarise(list(items)), collections=list(items))
