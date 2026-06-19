"""Unit tests for the semantic near-duplicate detector (alerts/semdup.py)
and its DuplicateDetector adapter step."""
from __future__ import annotations

import asyncio

import pytest

from server.alerts import detectors, semdup
from server.alerts.models import AlertType, Severity

# A chunk's text must clear EM_ALERTS_SEMDUP_MIN_CHARS (default 80).
LONG_A = "The quarterly revenue report shows strong growth across all regions " * 2
LONG_B = "Completely unrelated content about feline behaviour and nap schedules " * 2


def _chunk(cid, text, file_path, emb):
    return {"id": cid, "text": text, "file_path": file_path, "chunk_index": 0, "embedding": emb}


# ── pure clustering ───────────────────────────────────────────────────
def test_identical_vectors_cluster():
    chunks = [
        _chunk("a", LONG_A, "doc1.pdf", [1.0, 0.0, 0.0]),
        _chunk("b", LONG_A, "doc2.pdf", [1.0, 0.0, 0.0]),
    ]
    clusters = semdup.find_duplicate_clusters(chunks, threshold=0.92)
    assert len(clusters) == 1
    assert clusters[0].max_score == pytest.approx(1.0, abs=1e-5)
    assert clusters[0].redundant == 1
    assert clusters[0].cross_file is True  # different files


def test_orthogonal_vectors_do_not_cluster():
    chunks = [
        _chunk("a", LONG_A, "doc1.pdf", [1.0, 0.0, 0.0]),
        _chunk("b", LONG_B, "doc2.pdf", [0.0, 1.0, 0.0]),
    ]
    assert semdup.find_duplicate_clusters(chunks, threshold=0.92) == []


def test_threshold_is_respected():
    # cosine ≈ 0.8944 between (1,0) and (2,1)
    chunks = [
        _chunk("a", LONG_A, "d.pdf", [1.0, 0.0]),
        _chunk("b", LONG_A, "d.pdf", [2.0, 1.0]),
    ]
    assert semdup.find_duplicate_clusters(chunks, threshold=0.92) == []
    clus = semdup.find_duplicate_clusters(chunks, threshold=0.85)
    assert len(clus) == 1 and clus[0].cross_file is False  # same file


def test_min_chars_filters_short_chunks():
    chunks = [
        _chunk("a", "tiny", "d.pdf", [1.0, 0.0]),
        _chunk("b", "tiny", "d.pdf", [1.0, 0.0]),
    ]
    assert semdup.find_duplicate_clusters(chunks, threshold=0.9, min_chars=80) == []


def test_chunks_without_embeddings_ignored():
    chunks = [
        _chunk("a", LONG_A, "d.pdf", []),
        {"id": "b", "text": LONG_A, "file_path": "d.pdf"},  # no embedding key
    ]
    assert semdup.find_duplicate_clusters(chunks, threshold=0.9) == []


def test_transitive_clustering_groups_three():
    chunks = [
        _chunk("a", LONG_A, "d1.pdf", [1.0, 0.0, 0.0]),
        _chunk("b", LONG_A, "d2.pdf", [1.0, 0.0, 0.0]),
        _chunk("c", LONG_A, "d3.pdf", [1.0, 0.0, 0.0]),
    ]
    clusters = semdup.find_duplicate_clusters(chunks, threshold=0.92)
    assert len(clusters) == 1
    assert len(clusters[0].members) == 3
    assert clusters[0].redundant == 2


# ── pure-python fallback parity ───────────────────────────────────────
def test_pairs_above_pure_python_matches(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def _no_numpy(name, *a, **k):
        if name == "numpy":
            raise ImportError("forced")
        return real_import(name, *a, **k)

    vectors = [[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]
    monkeypatch.setattr(builtins, "__import__", _no_numpy)
    pairs = semdup._pairs_above(vectors, 0.92)
    assert pairs == [(0, 1, pytest.approx(1.0, abs=1e-6))]


# ── alert rendering ───────────────────────────────────────────────────
def test_build_alert_shape():
    chunks = [
        _chunk("a", LONG_A, "doc1.pdf", [1.0, 0.0, 0.0]),
        _chunk("b", LONG_A, "doc2.pdf", [1.0, 0.0, 0.0]),
    ]
    clusters = semdup.find_duplicate_clusters(chunks, threshold=0.92)
    a = semdup.build_alert("vault", clusters, model="openai/x", threshold=0.92)
    assert a.type == AlertType.duplicate
    assert a.detector_rule == "semantic.chunk_cosine"
    assert a.sub_type == "Near-duplicate content"
    assert a.fingerprint == "duplicate:semantic:vault"
    assert a.correlation_id == "em:collection:vault"
    assert a.severity in (Severity.medium, Severity.high)
    assert a.rca_summary and a.runbook_steps and a.suggested_actions and a.evidence


def test_build_alert_high_severity_when_many_redundant():
    chunks = [_chunk(str(i), LONG_A, f"d{i}.pdf", [1.0, 0.0, 0.0]) for i in range(22)]
    clusters = semdup.find_duplicate_clusters(chunks, threshold=0.92)
    a = semdup.build_alert("vault", clusters, model="m", threshold=0.92)
    assert a.severity == Severity.high  # 21 redundant >= 20


# ── upstream-cluster payload adaptation ───────────────────────────────
def test_clusters_from_payload():
    payload = {
        "model": "m",
        "clusters": [
            {"max_score": 0.97, "members": [
                {"id": "a", "file_path": "d1.pdf", "text": LONG_A},
                {"id": "b", "file_path": "d2.pdf", "text": LONG_A},
            ]},
            {"max_score": 0.99, "members": [{"id": "c", "file_path": "d3.pdf", "text": LONG_A}]},
        ],
    }
    clusters = semdup.clusters_from_payload(payload)
    assert len(clusters) == 1  # singleton member cluster dropped
    assert clusters[0].max_score == pytest.approx(0.97)
    assert clusters[0].cross_file is True


def test_clusters_from_payload_empty():
    assert semdup.clusters_from_payload(None) == []
    assert semdup.clusters_from_payload({"clusters": []}) == []


# ── detector adapter (_semantic_drafts) ───────────────────────────────
class _FakeBackend:
    """Mimics the upstream-clustering contract: returns clusters, not vectors."""
    def __init__(self, payload, *, raise_exc=None):
        self._payload = payload
        self._raise = raise_exc

    async def get_chunk_duplicates(self, name, *, threshold, min_chars, limit):
        if self._raise:
            raise self._raise
        return self._payload


def test_semantic_drafts_emits_alert(monkeypatch):
    payload = {
        "model": "test-embed",
        "clusters": [
            {"max_score": 0.98, "members": [
                {"id": "a", "file_path": "doc1.pdf", "text": LONG_A},
                {"id": "b", "file_path": "doc2.pdf", "text": LONG_A},
            ]},
        ],
    }
    import server.upstream as up
    monkeypatch.setattr(up, "get_upstream", lambda: _FakeBackend(payload))

    det = detectors.DuplicateDetector()
    drafts = asyncio.run(det._semantic_drafts([{"name": "vault", "cognify_status": "succeeded"}]))
    assert len(drafts) == 1
    assert drafts[0].detector_rule == "semantic.chunk_cosine"
    assert drafts[0].source_agent == "EM semantic dedup (test-embed)"
    assert drafts[0].fingerprint == "duplicate:semantic:vault"


def test_semantic_drafts_degrades_when_wrapper_unavailable(monkeypatch):
    from server.backends import BackendError
    import server.upstream as up
    monkeypatch.setattr(up, "get_upstream", lambda: _FakeBackend(None, raise_exc=BackendError(404, "no wrapper")))

    det = detectors.DuplicateDetector()
    drafts = asyncio.run(det._semantic_drafts([{"name": "vault", "cognify_status": "succeeded"}]))
    assert drafts == []
