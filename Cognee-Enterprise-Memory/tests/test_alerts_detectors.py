"""Unit tests for the alerts detectors (pure logic — no DB / network).

We exercise the detectors' ``run`` directly with synthetic collection
records, so nothing touches Postgres or upstream cognee.
"""
import asyncio
from datetime import datetime, timedelta, timezone

from server.alerts import detectors
from server.alerts.models import AlertType, Severity
from server.config import settings


def _iso(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()


def _collection(name: str, *, status: str = "succeeded", built_days_ago: float | None = 30) -> dict:
    return {
        "name": name,
        "cognify_status": status,
        "cognify_finished_at": None if built_days_ago is None else _iso(built_days_ago),
    }


def _run(detector, collections):
    return asyncio.run(detector.run(collections=collections))


# ── StaleContentDetector ──────────────────────────────────────────────
def test_stale_detector_flags_old_collection():
    det = detectors.StaleContentDetector()
    age = settings.alerts_stale_days + 30        # stale, but < 2x → medium
    drafts = _run(det, [_collection("kyc", built_days_ago=age)])
    assert len(drafts) == 1
    d = drafts[0]
    assert d.type == AlertType.stale_content
    assert d.severity == Severity.medium
    assert d.collection == "kyc"
    assert d.fingerprint == "stale_content:kyc"
    assert d.detector_rule == "freshness.last_build_age"


def test_stale_detector_escalates_to_high_past_2x():
    det = detectors.StaleContentDetector()
    age = settings.alerts_stale_days * 2 + 5      # >= 2x → high
    drafts = _run(det, [_collection("kyc", built_days_ago=age)])
    assert drafts[0].severity == Severity.high


def test_stale_detector_ignores_fresh_collection():
    det = detectors.StaleContentDetector()
    fresh = max(0, settings.alerts_stale_days - 5)
    assert _run(det, [_collection("kyc", built_days_ago=fresh)]) == []


def test_stale_detector_ignores_unbuilt_or_unfinished():
    det = detectors.StaleContentDetector()
    # Not cognified yet, and cognified-but-no-timestamp → both skipped.
    records = [
        _collection("pending", status="pending", built_days_ago=None),
        _collection("nots", status="succeeded", built_days_ago=None),
    ]
    assert _run(det, records) == []


def test_stale_detector_only_succeeded():
    det = detectors.StaleContentDetector()
    age = settings.alerts_stale_days + 30
    records = [_collection("failed_one", status="failed", built_days_ago=age)]
    assert _run(det, records) == []


# ── Hallucination stays a documented no-op ────────────────────────────
def test_hallucination_detector_is_noop():
    age = settings.alerts_stale_days + 100
    cols = [_collection("anything", built_days_ago=age)]
    assert _run(detectors.HallucinationDetector(), cols) == []


# PII / policy are now real graph-driven detectors: with no graph nodes they
# emit nothing (nothing to scan / evaluate), so they're safely empty here.
def test_pii_and_policy_empty_without_graph_nodes(monkeypatch):
    async def _no_nodes(_name):
        return []
    monkeypatch.setattr(detectors, "_fetch_nodes", _no_nodes)
    cols = [_collection("anything")]
    assert _run(detectors.PIIDetector(), cols) == []
    assert _run(detectors.PolicyDetector(), cols) == []


def test_registry_covers_every_alert_type():
    assert set(detectors.REGISTRY.keys()) == set(AlertType)


# ── Duplicate detection — pure helpers (graph-level, no network) ───────
def _node(nid, label, type_="Entity", file_path=""):
    return {"id": nid, "label": label, "type": type_, "file_path": file_path}


def test_duplicate_entity_groups_collapses_normalised_labels():
    nodes = [
        _node("1", "Acme Corp"),
        _node("2", "  acme   corp! "),          # same after normalisation
        _node("3", "Acme Corp"),                 # third member
        _node("4", "Globex"),                    # unique → ignored
        _node("c1", "Acme Corp", type_="DocumentChunk"),  # chunk → excluded
    ]
    groups = detectors.duplicate_entity_groups(nodes)
    assert set(groups.keys()) == {"acme corp"}
    assert sorted(groups["acme corp"]) == ["1", "2", "3"]


def test_duplicate_entity_groups_ignores_single_and_blank():
    nodes = [_node("1", "Solo"), _node("2", ""), _node("3", "   ")]
    assert detectors.duplicate_entity_groups(nodes) == {}


def test_document_basenames_normalises_paths():
    nodes = [
        _node("d1", "doc", type_="TextDocument", file_path="C:\\data\\Policy.PDF"),
        _node("c1", "chunk", type_="DocumentChunk", file_path="/srv/data/policy.pdf"),
        _node("e1", "Entity", file_path="/ignored/for/entities"),  # entities skipped
    ]
    assert detectors.document_basenames(nodes) == {"policy.pdf"}


def test_cross_collection_duplicate_docs():
    idx = {
        "kyc": {"policy.pdf", "kyc.txt"},
        "aml": {"policy.pdf"},
        "ops": {"runbook.md"},
    }
    dupes = detectors.cross_collection_duplicate_docs(idx)
    assert dupes == {"policy.pdf": ["aml", "kyc"]}


def test_intra_collection_duplicate_docs_flags_same_file_twice():
    nodes = [
        _node("d1", "policy", type_="TextDocument", file_path="/a/policy.pdf"),
        _node("d2", "policy", type_="TextDocument", file_path="/b/policy.pdf"),  # same basename, 2nd node
        _node("d3", "other", type_="TextDocument", file_path="/a/other.pdf"),    # unique
        _node("c1", "chunk", type_="DocumentChunk", file_path="/a/policy.pdf"),  # chunk → excluded
    ]
    dupes = detectors.intra_collection_duplicate_docs(nodes)
    assert set(dupes.keys()) == {"policy.pdf"}
    assert sorted(dupes["policy.pdf"]) == ["d1", "d2"]


def test_intra_collection_duplicate_docs_single_copy_is_clean():
    nodes = [_node("d1", "policy", type_="TextDocument", file_path="/a/policy.pdf")]
    assert detectors.intra_collection_duplicate_docs(nodes) == {}
