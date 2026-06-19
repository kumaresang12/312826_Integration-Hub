"""Semantic near-duplicate detection over a collection's document chunks.

Cognify-time signal that the structural duplicate detector cannot produce:
chunks whose embeddings are highly similar (cosine >= threshold) — i.e.
near-duplicate CONTENT, within the same file or across files in a collection.
This catches paraphrased / re-formatted / lightly-edited copies that Cognee's
content-hash dedup (which only collapses byte-identical documents) leaves in
the graph.

This module owns how a near-duplicate finding renders as an alert
(:func:`build_alert`). Clustering itself runs UPSTREAM (the wrapper embeds +
clusters server-side so embeddings never cross the wire); :func:`clusters_from_
payload` adapts that response. :func:`find_duplicate_clusters` keeps a local
embedding-based clustering path too, for backends that return raw embeddings
and for unit tests.

Pure functions here take plain chunk dicts ``{id, text, file_path, embedding?}``
so they're trivially unit-testable without any backend or network.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Sequence

from .common import ESCALATION, collection_correlation
from .models import (
    AlertCreate,
    AlertType,
    ContributingFactor,
    Evidence,
    KeySignal,
    Ownership,
    RunbookStep,
    Severity,
    SuggestedAction,
)

logger = logging.getLogger(__name__)


@dataclass
class DupCluster:
    """A group of mutually near-duplicate chunks."""
    members: list[dict[str, Any]] = field(default_factory=list)
    max_score: float = 0.0

    @property
    def files(self) -> list[str]:
        seen: list[str] = []
        for m in self.members:
            f = _basename(m.get("file_path")) or "(unknown)"
            if f not in seen:
                seen.append(f)
        return seen

    @property
    def cross_file(self) -> bool:
        return len(self.files) > 1

    @property
    def redundant(self) -> int:
        return max(0, len(self.members) - 1)


def _basename(path: Any) -> str:
    if not path:
        return ""
    return str(path).replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def _valid(chunk: dict[str, Any], min_chars: int) -> bool:
    text = chunk.get("text")
    emb = chunk.get("embedding")
    return (
        isinstance(text, str)
        and len(text.strip()) >= min_chars
        and isinstance(emb, (list, tuple))
        and len(emb) > 0
    )


def _pairs_above(
    vectors: Sequence[Sequence[float]], threshold: float
) -> list[tuple[int, int, float]]:
    """All (i<j, score) pairs with cosine similarity >= threshold.

    Uses numpy when available (normalised matrix · its transpose); falls back to
    a pure-Python O(n²·d) double loop so the module imports without numpy.
    """
    n = len(vectors)
    if n < 2:
        return []
    try:
        import numpy as np  # local import keeps numpy optional

        M = np.asarray(vectors, dtype="float32")
        norms = np.linalg.norm(M, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        M = M / norms
        sims = M @ M.T
        iu = np.triu_indices(n, k=1)
        scores = sims[iu]
        keep = np.nonzero(scores >= threshold)[0]
        return [(int(iu[0][k]), int(iu[1][k]), float(scores[k])) for k in keep]
    except Exception:  # noqa: BLE001 — numpy missing or failed → pure-Python
        normed: list[list[float]] = []
        for v in vectors:
            s = math.sqrt(sum(float(x) * float(x) for x in v))
            normed.append([float(x) / s for x in v] if s else [float(x) for x in v])
        pairs: list[tuple[int, int, float]] = []
        for i in range(n):
            vi = normed[i]
            for j in range(i + 1, n):
                vj = normed[j]
                score = sum(a * b for a, b in zip(vi, vj))
                if score >= threshold:
                    pairs.append((i, j, score))
        return pairs


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def find_duplicate_clusters(
    chunks: Sequence[dict[str, Any]],
    *,
    threshold: float,
    min_chars: int = 0,
) -> list[DupCluster]:
    """Group chunks into near-duplicate clusters (transitive over the threshold).

    Returns clusters of >= 2 chunks, sorted by size then similarity (largest /
    most-similar first). Chunks lacking text/embedding or shorter than
    ``min_chars`` are ignored.
    """
    valid = [c for c in chunks if _valid(c, min_chars)]
    if len(valid) < 2:
        return []
    vectors = [c["embedding"] for c in valid]
    pairs = _pairs_above(vectors, threshold)
    if not pairs:
        return []

    uf = _UnionFind(len(valid))
    for i, j, _ in pairs:
        uf.union(i, j)

    by_root: dict[int, list[int]] = {}
    score_by_root: dict[int, float] = {}
    for i, j, s in pairs:
        r = uf.find(i)
        score_by_root[r] = max(score_by_root.get(r, 0.0), s)
    for idx in range(len(valid)):
        r = uf.find(idx)
        by_root.setdefault(r, []).append(idx)

    clusters: list[DupCluster] = []
    for root, members in by_root.items():
        if len(members) < 2:
            continue
        clusters.append(DupCluster(
            members=[valid[i] for i in members],
            max_score=score_by_root.get(root, 0.0),
        ))
    clusters.sort(key=lambda c: (len(c.members), c.max_score), reverse=True)
    return clusters


def clusters_from_payload(payload: dict[str, Any] | None) -> list[DupCluster]:
    """Adapt the upstream ``/chunks/duplicates`` response into DupClusters.

    The upstream wrapper does the embedding + cosine clustering server-side (so
    embeddings never cross the wire); EM just renders the returned clusters.
    Each member carries ``{id, file_path, chunk_index, text}``.
    """
    out: list[DupCluster] = []
    for c in (payload or {}).get("clusters") or []:
        members = c.get("members") or []
        if len(members) < 2:
            continue
        out.append(DupCluster(members=list(members), max_score=float(c.get("max_score") or 0.0)))
    return out


def _snippet(text: str, n: int = 120) -> str:
    s = " ".join(str(text).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def build_alert(
    collection: str,
    clusters: list[DupCluster],
    *,
    model: str,
    threshold: float,
) -> AlertCreate:
    """Render near-duplicate clusters as a single per-collection alert."""
    redundant = sum(c.redundant for c in clusters)
    cross_file = sum(1 for c in clusters if c.cross_file)
    max_sim = max((c.max_score for c in clusters), default=0.0)
    severity = Severity.high if redundant >= 20 else Severity.medium

    engine = model or "embedding"
    key_signals = [
        KeySignal(label="Duplicate clusters", value=str(len(clusters)), trend="up"),
        KeySignal(label="Redundant chunks", value=str(redundant), trend="up"),
        KeySignal(label="Top similarity", value=f"{round(max_sim * 100)}%"),
        KeySignal(label="Cross-file clusters", value=str(cross_file)),
    ]
    evidence: list[Evidence] = []
    for c in clusters[:6]:
        files = ", ".join(c.files)
        sample = _snippet(c.members[0].get("text", ""))
        evidence.append(Evidence(
            kind="CHUNK",
            label=f"{len(c.members)} chunks @ {round(c.max_score * 100)}%",
            detail=f"files: {files} — e.g. “{sample}”",
        ))

    return AlertCreate(
        type=AlertType.duplicate,
        title=f"{len(clusters)} near-duplicate content cluster(s) in '{collection}'",
        severity=severity,
        source_agent=f"EM semantic dedup ({engine})",
        detector_rule="semantic.chunk_cosine",
        sub_type="Near-duplicate content",
        fingerprint=f"duplicate:semantic:{collection}",
        correlation_id=collection_correlation(collection),
        collection=collection,
        ai_summary=(
            f"{len(clusters)} cluster(s) of near-duplicate chunks (cosine ≥ "
            f"{threshold:.2f}, {redundant} redundant chunk(s), {cross_file} spanning "
            f"multiple files) were found in '{collection}'. Unlike byte-identical "
            f"documents (which Cognee dedups at ingest), this is overlapping/"
            f"paraphrased CONTENT that bloats the graph and skews retrieval. Review "
            f"and consolidate the redundant sources."
        ),
        key_signals=key_signals,
        rca_summary=(
            f"Embedding similarity over the collection's chunks surfaced {len(clusters)} "
            f"near-duplicate group(s). The same or lightly-edited content was ingested "
            f"more than once (different filenames or small edits evade content-hash "
            f"dedup), so multiple chunks now encode the same information."
        ),
        rca_confidence=round(min(95.0, max_sim * 100)),
        rca_signals_count=len(clusters),
        contributing_factors=[
            ContributingFactor(label="Overlapping/duplicated source content ingested",
                               category="Data", weight=70.0),
            ContributingFactor(label="No semantic de-duplication at ingest",
                               category="Pipeline", weight=30.0),
        ],
        evidence=evidence,
        runbook_title="Consolidate near-duplicate content",
        runbook_steps=[
            RunbookStep(id=1, text=f"Review the flagged chunk clusters in '{collection}'."),
            RunbookStep(id=2, text="Confirm true duplicates (semantic match can include legit reuse)."),
            RunbookStep(id=3, text="Remove or merge the redundant source documents at the origin."),
            RunbookStep(id=4, text=f"Re-run cognify on '{collection}' and re-scan to confirm clearance."),
        ],
        suggested_actions=[
            SuggestedAction(
                id="consolidate-dup-content", title="Consolidate redundant content",
                description=f"Merge/remove the {redundant} redundant chunk source(s) in '{collection}'.",
                confidence=round(min(90.0, max_sim * 100)),
                impact=f"-{redundant} redundant chunk(s)", eta="~5m",
                risk="medium", reversible=True, approvals="none",
            ),
        ],
        ownership=Ownership(escalation_policy=ESCALATION, runbook="Consolidate near-duplicate content"),
        tags=["duplicate", "semantic"],
    )
