"""Alerts HTTP API — the contract the UI integrates against.

All routes are under ``/api/v1/alerts``. See ``ALERTS.md`` for the full
contract + examples.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from .models import (
    AlertCreate,
    AlertDetail,
    AlertEvent,
    AlertListItem,
    AlertSummary,
    AssignRequest,
    NoteRequest,
    ScanRequest,
    TransitionRequest,
)
from . import service, store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


# ── Summary / list ────────────────────────────────────────────────────
@router.get("/summary", response_model=AlertSummary)
async def alerts_summary() -> AlertSummary:
    """Dashboard cards + by-type/severity/status breakdowns."""
    return AlertSummary(**await service.summary_with_cards())


@router.get("", response_model=list[AlertListItem])
async def list_alerts(
    type: str | None = Query(None, description="hallucination|stale_content|duplicate|pii_flag|policy"),
    severity: str | None = Query(None, description="critical|high|medium|low"),
    status: str | None = Query(None, description="open|acknowledged|resolved|dismissed"),
    source: str | None = Query(None, description="substring match on source/agent"),
    collection: str | None = None,
    category: str | None = Query(None, description="alert|policy (alert origin)"),
    dataset_id: str | None = Query(None, description="EM-DS-NNNNNN public dataset id"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> list[AlertListItem]:
    rows = await store.list_alerts(
        type_=type, severity=severity, status=status, source=source,
        collection=collection, category=category, dataset_id=dataset_id,
        limit=limit, offset=offset,
    )
    return [AlertListItem(**service.to_list_item(r)) for r in rows]


# ── Create / ingest (detectors + external systems) ────────────────────
@router.post("", response_model=AlertDetail, status_code=201)
async def create_alert(payload: AlertCreate) -> AlertDetail:
    """Ingest an alert. Repeated detections with the same ``fingerprint``
    bump occurrences instead of creating duplicates."""
    row = await service.create_alert(payload)
    events = await store.list_events(row["uid"])
    return AlertDetail(**service.to_detail(row, events))


# ── Scan (run built-in detectors now) ─────────────────────────────────
@router.post("/scan")
async def scan(req: ScanRequest) -> dict:
    """Run the built-in detectors (currently: stale-content) and persist any
    alerts. ``collection`` limits scope; ``types`` limits detectors."""
    return await service.run_scan(collection=req.collection, types=req.types or None)


# ── Seed (demo data for UI integration) ───────────────────────────────
@router.post("/seed")
async def seed(reset: bool = Query(False, description="wipe existing alerts first")) -> dict:
    from .seed import seed_demo
    return await seed_demo(reset=reset)


# ── Detail ────────────────────────────────────────────────────────────
@router.get("/{uid}", response_model=AlertDetail)
async def get_alert(uid: str) -> AlertDetail:
    row = await store.get_alert(uid)
    if not row:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid)
    return AlertDetail(**await service.detail_with_related(row, events))


# ── Lifecycle transitions ─────────────────────────────────────────────
@router.post("/{uid}/acknowledge", response_model=AlertDetail)
async def acknowledge(uid: str, req: TransitionRequest) -> AlertDetail:
    row = await service.acknowledge(uid, actor=req.actor, actor_kind=req.actor_kind.value, note=req.note)
    if not row:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid)
    return AlertDetail(**service.to_detail(row, events))


@router.post("/{uid}/resolve", response_model=AlertDetail)
async def resolve(uid: str, req: TransitionRequest) -> AlertDetail:
    row = await service.resolve(uid, actor=req.actor, actor_kind=req.actor_kind.value, note=req.note)
    if not row:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid)
    return AlertDetail(**service.to_detail(row, events))


@router.post("/{uid}/dismiss", response_model=AlertDetail)
async def dismiss(uid: str, req: TransitionRequest) -> AlertDetail:
    row = await service.dismiss(uid, actor=req.actor, actor_kind=req.actor_kind.value, note=req.note)
    if not row:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid)
    return AlertDetail(**service.to_detail(row, events))


@router.post("/{uid}/assign", response_model=AlertDetail)
async def assign(uid: str, req: AssignRequest) -> AlertDetail:
    row = await service.assign(
        uid, owner_team=req.owner_team, on_call=req.on_call,
        actor=req.actor, actor_kind=req.actor_kind.value,
    )
    if not row:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid)
    return AlertDetail(**service.to_detail(row, events))


# ── Activity log ──────────────────────────────────────────────────────
@router.get("/{uid}/activity", response_model=list[AlertEvent])
async def activity(
    uid: str,
    actor_kind: str | None = Query(None, description="system|ai|human|integration"),
) -> list[AlertEvent]:
    if await store.get_alert(uid) is None:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid, actor_kind=actor_kind)
    return [AlertEvent(**e) for e in events]


@router.post("/{uid}/activity", response_model=AlertEvent, status_code=201)
async def add_activity(uid: str, req: NoteRequest) -> AlertEvent:
    ev = await service.add_note(
        uid, actor=req.actor, actor_kind=req.actor_kind.value,
        action=req.action, message=req.message,
    )
    if not ev:
        raise HTTPException(404, f"alert {uid!r} not found")
    return AlertEvent(**ev)


# ── Runbook step toggle ───────────────────────────────────────────────
@router.post("/{uid}/runbook/{step_id}", response_model=AlertDetail)
async def toggle_runbook(uid: str, step_id: int, done: bool = Query(True)) -> AlertDetail:
    row = await service.toggle_runbook_step(uid, step_id, done)
    if not row:
        raise HTTPException(404, f"alert {uid!r} not found")
    events = await store.list_events(uid)
    return AlertDetail(**service.to_detail(row, events))
