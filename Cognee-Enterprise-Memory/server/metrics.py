"""Pure, dependency-free metric formulas for a single collection.

Everything here is computed from data we ALREADY have — the upstream
knowledge graph (nodes/edges) plus the collection's local timestamps —
so no external tooling (PII scanner, LLM judge, time-series store) is
required. The functions are intentionally side-effect-free so they're
trivially unit-testable and reusable by any router.

What this module deliberately does NOT compute (and why):
    * hallucination rate  → needs a retrieval-eval harness + LLM judge
    * PII detections       → needs a PII classifier (e.g. Presidio) at ingest
    * ingestion throughput / per-document freshness → needs per-document
      ingestion timestamps, which upstream cognee's visualize surface does
      not expose. Freshness here is therefore COLLECTION-LEVEL (age of the
      last successful graph build), not per-document.

See ``server/routers/metrics.py`` for the HTTP surface and the matching
``docs``-style explanation of each formula.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable

# Node ``type`` strings cognee emits for chunked source documents vs. whole
# documents. Anything that is neither is treated as an extracted entity.
# These are the BACKEND-AGNOSTIC DEFAULTS — a non-cognee backend may use a
# different vocabulary, so they're overridable via ``EM_METRICS_CHUNK_TYPES``
# / ``EM_METRICS_DOCUMENT_TYPES`` (see ``server/config.py``). Functions here
# accept the sets as parameters so the module stays config-free and pure.
DEFAULT_CHUNK_TYPES: frozenset[str] = frozenset({"documentchunk", "textchunk", "chunk"})
DEFAULT_DOCUMENT_TYPES: frozenset[str] = frozenset({
    "document", "textdocument", "pdfdocument", "audiodocument", "imagedocument",
})

# Back-compat aliases (older imports). Prefer passing the configurable sets
# from ``settings`` into the functions below.
CHUNK_TYPES = DEFAULT_CHUNK_TYPES
DOCUMENT_TYPES = DEFAULT_DOCUMENT_TYPES

# Health categories.
HEALTH_ACTIVE = "active"
HEALTH_REVIEW = "review"
HEALTH_PENDING = "pending"
HEALTH_FAILED = "failed"

# Freshness buckets.
FRESH = "fresh"
AGING = "aging"
STALE = "stale"
FRESH_UNKNOWN = "unknown"


@dataclass
class Stats:
    documents: int = 0
    chunks: int = 0
    entities: int = 0
    edges: int = 0
    nodes: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "documents": self.documents,
            "chunks": self.chunks,
            "entities": self.entities,
            "edges": self.edges,
            "nodes": self.nodes,
        }


@dataclass
class Ratios:
    chunks_per_document: float = 0.0
    entities_per_document: float = 0.0
    edges_per_entity: float = 0.0
    graph_density: float = 0.0  # edges / nodes

    def as_dict(self) -> dict[str, float]:
        return {
            "chunks_per_document": round(self.chunks_per_document, 3),
            "entities_per_document": round(self.entities_per_document, 3),
            "edges_per_entity": round(self.edges_per_entity, 3),
            "graph_density": round(self.graph_density, 3),
        }


@dataclass
class QualityIndex:
    score: float = 0.0  # 0..100
    extraction: float = 0.0  # 0..1 component
    connectivity: float = 0.0  # 0..1 component
    richness: float = 0.0  # 0..1 component

    def as_dict(self) -> dict[str, float]:
        return {
            "score": round(self.score, 1),
            "components": {
                "extraction": round(self.extraction, 3),
                "connectivity": round(self.connectivity, 3),
                "richness": round(self.richness, 3),
            },
        }


@dataclass
class Freshness:
    bucket: str = FRESH_UNKNOWN
    age_days: float | None = None
    last_built_at: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "bucket": self.bucket,
            "age_days": None if self.age_days is None else round(self.age_days, 2),
            "last_built_at": self.last_built_at,
        }


@dataclass
class CollectionMetrics:
    stats: Stats = field(default_factory=Stats)
    ratios: Ratios = field(default_factory=Ratios)
    quality_index: QualityIndex = field(default_factory=QualityIndex)
    trust: int = 0
    health: str = HEALTH_PENDING
    freshness: Freshness = field(default_factory=Freshness)


# ── Stats ─────────────────────────────────────────────────────────────
def derive_stats(
    graph_json: dict[str, Any],
    *,
    chunk_types: Iterable[str] = DEFAULT_CHUNK_TYPES,
    document_types: Iterable[str] = DEFAULT_DOCUMENT_TYPES,
) -> Stats:
    """Count documents / chunks / entities / edges from the upstream graph.

    ``documents`` = number of DISTINCT ``file_path`` values across chunk and
    document nodes (so re-uploading the same path is not double-counted).
    ``chunks`` and ``entities`` are node counts by type; ``edges``/``nodes``
    are list lengths.

    ``chunk_types`` / ``document_types`` classify node ``type`` strings
    (case-insensitive); override per backend via ``settings``.
    """
    chunk_set = {str(t).lower() for t in chunk_types}
    document_set = {str(t).lower() for t in document_types}
    sub = (graph_json or {}).get("subgraph") or {}
    nodes = sub.get("nodes") or []
    edges = sub.get("edges") or []
    doc_paths: set[str] = set()
    chunks = 0
    entities = 0
    for n in nodes:
        t = str(n.get("type") or "").lower()
        if t in chunk_set:
            chunks += 1
            fp = n.get("file_path") or ""
            if fp:
                doc_paths.add(fp)
        elif t in document_set:
            fp = n.get("file_path") or n.get("id") or ""
            if fp:
                doc_paths.add(fp)
        else:
            entities += 1
    return Stats(
        documents=len(doc_paths),
        chunks=chunks,
        entities=entities,
        edges=len(edges),
        nodes=len(nodes),
    )


# ── Ratios ────────────────────────────────────────────────────────────
def derive_ratios(s: Stats) -> Ratios:
    """Intermediate density ratios that feed the quality index.

    All divisions are guarded with ``max(1, x)`` so empty graphs yield 0.
    """
    docs = max(1, s.documents)
    entities = max(1, s.entities)
    nodes = max(1, s.nodes)
    return Ratios(
        chunks_per_document=s.chunks / docs,
        entities_per_document=s.entities / docs,
        edges_per_entity=s.edges / entities,
        graph_density=s.edges / nodes,
    )


# ── Quality index ─────────────────────────────────────────────────────
def quality_index(
    s: Stats,
    *,
    target_chunks_per_doc: float,
    target_edges_per_entity: float,
    target_entities_per_doc: float,
    weights: Iterable[float],
) -> QualityIndex:
    r"""Composite 0..100 quality score from three normalised sub-scores.

    .. math::
        q_{extract}   &= \min(1, \tfrac{chunks}{docs \cdot C^*}) \\
        q_{connect}   &= \min(1, \tfrac{edges}{entities \cdot K^*}) \\
        q_{rich}      &= \min(1, \tfrac{entities}{docs \cdot E^*}) \\
        Quality       &= 100 \cdot (w_1 q_{extract} + w_2 q_{connect} + w_3 q_{rich})

    Weights are normalised internally, so they need not sum to 1. Targets
    (``C*``, ``K*``, ``E*``) are the ratios at which each component
    saturates to 1.0.
    """
    def _sat(numer: int, denom: float) -> float:
        if denom <= 0:
            return 0.0
        return max(0.0, min(1.0, numer / denom))

    q_extract = _sat(s.chunks, max(1, s.documents) * max(1e-9, target_chunks_per_doc))
    q_connect = _sat(s.edges, max(1, s.entities) * max(1e-9, target_edges_per_entity))
    q_rich = _sat(s.entities, max(1, s.documents) * max(1e-9, target_entities_per_doc))

    w = [float(x) for x in weights]
    if len(w) != 3 or sum(w) <= 0:
        w = [0.3, 0.4, 0.3]
    total = sum(w)
    w1, w2, w3 = (x / total for x in w)

    # An empty / un-built graph scores 0, not a weighted-zero artefact.
    if s.documents == 0 and s.nodes == 0:
        return QualityIndex(0.0, 0.0, 0.0, 0.0)

    score = 100.0 * (w1 * q_extract + w2 * q_connect + w3 * q_rich)
    return QualityIndex(
        score=score, extraction=q_extract, connectivity=q_connect, richness=q_rich
    )


# ── Trust (parity with collections.py heuristic) ──────────────────────
def trust_score(cognify_status: str | None, s: Stats) -> int:
    """0..99 trust heuristic, identical to the ``/datasets`` endpoint.

    ``0`` unless cognify succeeded with >=1 document; otherwise a floor of
    70 plus up to 25 for entity density (``entities / documents``).
    """
    if cognify_status != "succeeded" or s.documents == 0:
        return 0
    base = 70
    density = s.entities / max(1, s.documents)
    return max(0, min(99, base + int(min(25, density * 1.5))))


# ── Health ────────────────────────────────────────────────────────────
def health(cognify_status: str | None, s: Stats) -> str:
    if cognify_status == "failed":
        return HEALTH_FAILED
    if cognify_status == "succeeded":
        return HEALTH_ACTIVE if s.entities > 0 else HEALTH_REVIEW
    return HEALTH_PENDING


# ── Freshness (collection-level) ──────────────────────────────────────
def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def freshness(
    last_built_iso: str | None,
    *,
    fresh_days: int,
    aging_days: int,
    now: datetime | None = None,
) -> Freshness:
    """Bucket the collection by the age of its last successful build.

    ``age = now - last_built``; ``fresh`` if ``age <= fresh_days``,
    ``aging`` if ``<= aging_days``, else ``stale``. Returns ``unknown``
    when there is no build timestamp (never cognified).
    """
    built = _parse_iso(last_built_iso)
    if built is None:
        return Freshness(bucket=FRESH_UNKNOWN, age_days=None, last_built_at=None)
    now = now or datetime.now(timezone.utc)
    age_days = max(0.0, (now - built).total_seconds() / 86400.0)
    if age_days <= fresh_days:
        bucket = FRESH
    elif age_days <= aging_days:
        bucket = AGING
    else:
        bucket = STALE
    return Freshness(bucket=bucket, age_days=age_days, last_built_at=built.isoformat())
