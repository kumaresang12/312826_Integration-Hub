"""Unit tests for alerts service pure helpers (no DB / network).

Covers record mapping, SLA computation, lifecycle assembly, and response
shaping — the logic the UI depends on.
"""
from datetime import datetime, timedelta, timezone

from server.alerts import service
from server.alerts.models import (
    AlertCreate,
    AlertType,
    KeySignal,
    Ownership,
    Severity,
    Status,
)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


# ── _record_from_create ───────────────────────────────────────────────
def test_record_mapping_defaults_and_nesting():
    payload = AlertCreate(
        type=AlertType.hallucination,
        title="x",
        severity=Severity.high,
        key_signals=[KeySignal(label="Confidence", value="74%")],
        ownership=Ownership(owner_team="Memory Platform"),
        rca_summary="root cause",
        rca_confidence=87.0,
    )
    rec = service._record_from_create(payload)
    assert rec["type"] == "hallucination"
    assert rec["status"] == Status.open.value          # default
    assert rec["priority"] == "P2"                       # high → P2
    assert rec["stage"] == "opened"
    assert rec["key_signals"] == [{"label": "Confidence", "value": "74%", "trend": None, "delta": None}]
    assert rec["ownership"]["owner_team"] == "Memory Platform"
    assert rec["rca"]["summary"] == "root cause"
    assert rec["rca"]["confidence"] == 87.0
    # SLA defaults applied from settings
    assert rec["ack_sla_seconds"] and rec["resolve_sla_seconds"]


def test_record_mapping_respects_explicit_status_and_priority():
    payload = AlertCreate(
        type=AlertType.policy, title="x", severity=Severity.low,
        status=Status.acknowledged, priority="P1",
    )
    rec = service._record_from_create(payload)
    assert rec["status"] == "acknowledged"
    assert rec["priority"] == "P1"


# ── _sla_state ────────────────────────────────────────────────────────
def test_sla_na_when_missing_inputs():
    assert service._sla_state(None, 1800, None)["state"] == "n/a"
    assert service._sla_state(_iso(datetime.now(timezone.utc)), None, None)["state"] == "n/a"


def test_sla_on_track_then_breached_when_open():
    now = datetime.now(timezone.utc)
    on = service._sla_state(_iso(now - timedelta(seconds=10)), 1800, None)
    assert on["state"] == "on_track"
    assert on["remaining_seconds"] > 0

    br = service._sla_state(_iso(now - timedelta(seconds=4000)), 1800, None)
    assert br["state"] == "breached"
    assert br["remaining_seconds"] < 0


def test_sla_met_vs_breached_when_done():
    start = datetime.now(timezone.utc) - timedelta(hours=1)
    met = service._sla_state(_iso(start), 1800, _iso(start + timedelta(seconds=600)))
    assert met["state"] == "met"
    late = service._sla_state(_iso(start), 1800, _iso(start + timedelta(seconds=2000)))
    assert late["state"] == "breached"


# ── _build_lifecycle ──────────────────────────────────────────────────
def test_build_lifecycle_marks_reached_and_keeps_first():
    now = datetime.now(timezone.utc)
    events = [
        {"action": "opened", "ts": _iso(now - timedelta(minutes=10)), "actor": "System"},
        {"action": "acknowledged", "ts": _iso(now - timedelta(minutes=5)), "actor": "Priya"},
        {"action": "acknowledged", "ts": _iso(now), "actor": "Someone Else"},
        {"action": "note", "ts": _iso(now), "actor": "x"},   # not a stage → ignored
    ]
    life = service._build_lifecycle(events)
    by = {s["stage"]: s for s in life}
    assert by["opened"]["reached"] is True
    assert by["acknowledged"]["reached"] is True
    assert by["acknowledged"]["actor"] == "Priya"           # first occurrence wins
    assert by["resolved"]["reached"] is False
    # All canonical stages are present and ordered.
    from server.alerts.models import STAGE_ORDER
    assert [s["stage"] for s in life] == STAGE_ORDER


# ── shaping ───────────────────────────────────────────────────────────
def _record(**over) -> dict:
    base = {
        "uid": "AL-000001", "title": "t", "type": "hallucination",
        "severity": "high", "priority": "P2", "status": "open",
        "source_agent": "agent", "collection": "c", "occurrences": 3,
        "first_seen": _iso(datetime.now(timezone.utc) - timedelta(minutes=5)),
        "last_seen": _iso(datetime.now(timezone.utc)),
        "ack_sla_seconds": 1800, "resolve_sla_seconds": 14400,
        "acknowledged_at": None, "resolved_at": None,
        "key_signals": [], "ownership": {}, "rca": {}, "remediation": {},
        "related_alerts": [], "tags": [],
    }
    base.update(over)
    return base


def test_to_list_item_shape():
    rec = _record()
    item = service.to_list_item(rec)
    assert item["uid"] == "AL-000001"
    assert item["type_label"] == "Hallucination"
    assert item["detected_at"] == rec["first_seen"]
    assert item["occurrences"] == 3


def test_to_detail_includes_sla_and_lifecycle():
    rec = _record()
    events = [{"action": "opened", "ts": rec["first_seen"], "actor": "System"}]
    detail = service.to_detail(rec, events)
    assert "sla" in detail and "acknowledge" in detail["sla"] and "resolve" in detail["sla"]
    assert isinstance(detail["lifecycle"], list) and len(detail["lifecycle"]) == 8
    assert detail["type_label"] == "Hallucination"
    assert detail["ownership"] == {} and detail["rca"] == {}
