"""Alerts business logic — create/dedup, lifecycle transitions, SLA, shaping.

Sits between the router (HTTP) and the store (SQL). Owns:

* turning an :class:`AlertCreate` into a persisted row (+ an ``opened`` event)
* the Open → Acknowledged → Resolved/Dismissed lifecycle transitions
  (each writes an activity-log event and advances the richer ``stage``)
* SLA computation (acknowledge + resolve) and lifecycle-stage assembly for
  the Alert-status screen
* mapping stored rows to the API response shapes
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from ..config import settings
from . import detectors, store
from .models import (
    SEVERITY_PRIORITY,
    STAGE_ORDER,
    AlertCreate,
    AlertType,
    Stage,
    Status,
    TYPE_LABELS,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


# ── Create / ingest ───────────────────────────────────────────────────
def _record_from_create(payload: AlertCreate) -> dict[str, Any]:
    sev = payload.severity.value
    record: dict[str, Any] = {
        "fingerprint": payload.fingerprint,
        "correlation_id": payload.correlation_id,
        "title": payload.title,
        "type": payload.type.value,
        "sub_type": payload.sub_type,
        "detector_rule": payload.detector_rule,
        "severity": sev,
        "priority": payload.priority or SEVERITY_PRIORITY.get(payload.severity, "P3"),
        "status": (payload.status or Status.open).value,
        "stage": Stage.opened.value,
        "source_agent": payload.source_agent,
        "environment": payload.environment,
        "region": payload.region,
        "tenant": payload.tenant,
        "category": payload.category or "alert",
        "collection": payload.collection,
        "document": payload.document,
        "collection_name": payload.collection_name,
        "dataset_id": payload.dataset_id,
        "document_pk": payload.document_pk,
        "docset_id": payload.docset_id,
        "definition_id": payload.definition_id,
        "chunks": payload.chunks,
        "ai_summary": payload.ai_summary,
        "customer_facing": payload.customer_facing,
        "blast_radius_queries": payload.blast_radius_queries,
        "agents_affected": payload.agents_affected,
        "users_impacted": payload.users_impacted,
        "ack_sla_seconds": payload.ack_sla_seconds or settings.alerts_ack_sla_seconds,
        "resolve_sla_seconds": payload.resolve_sla_seconds or settings.alerts_resolve_sla_seconds,
        "key_signals": [k.model_dump() for k in payload.key_signals],
        "ownership": payload.ownership.model_dump() if payload.ownership else {},
        "rca": {
            "summary": payload.rca_summary,
            "confidence": payload.rca_confidence,
            "signals_count": payload.rca_signals_count,
            "contributing_factors": [c.model_dump() for c in payload.contributing_factors],
            "evidence": [e.model_dump() for e in payload.evidence],
        },
        "remediation": {
            "runbook_title": payload.runbook_title,
            "runbook_steps": [s.model_dump() for s in payload.runbook_steps],
            "suggested_actions": [a.model_dump() for a in payload.suggested_actions],
        },
        "related_alerts": [r.model_dump() for r in payload.related_alerts],
        "tags": payload.tags,
    }
    if payload.uid:
        record["uid"] = payload.uid
    if payload.first_seen:
        record["first_seen"] = payload.first_seen
    if payload.last_seen:
        record["last_seen"] = payload.last_seen
    return record


async def _resolve_refs(payload: AlertCreate) -> None:
    """Fill collection_name/dataset_id/document_pk/docset_id from EM tables.

    Keeps the TEXT ``collection``/``document`` labels intact for display while
    resolving the real foreign keys so alerts are stored per-document and can be
    aggregated to collection level. Best-effort: unresolved refs stay NULL.
    """
    # Collection: prefer explicit collection_name, else the TEXT collection label.
    if not payload.collection_name and payload.collection:
        payload.collection_name = payload.collection
    if payload.collection_name and not payload.dataset_id:
        try:
            payload.dataset_id = await store.resolve_collection_ref(payload.collection_name)
        except Exception:  # noqa: BLE001 — resolution is best-effort
            payload.dataset_id = payload.dataset_id
    # Document: resolve em_files PK + docset_id from (collection, filename).
    if payload.collection_name and payload.document and (
        payload.document_pk is None or not payload.docset_id
    ):
        try:
            doc_pk, docset = await store.resolve_document_ref(
                payload.collection_name, payload.document
            )
            if payload.document_pk is None:
                payload.document_pk = doc_pk
            if not payload.docset_id:
                payload.docset_id = docset
        except Exception:  # noqa: BLE001
            pass


async def create_alert(payload: AlertCreate) -> dict[str, Any]:
    """Insert (or dedup) an alert. New alerts get an ``opened`` event."""
    if not payload.last_seen:
        payload.last_seen = _now()
    await _resolve_refs(payload)
    record = _record_from_create(payload)
    row = await store.insert_alert(record)
    # occurrences == 1 means a fresh insert (not a dedup bump) → log opening.
    if int(row.get("occurrences", 1)) == 1:
        existing = await store.list_events(row["uid"])
        if not existing:
            await store.add_event(
                row["uid"], action=Stage.opened.value, actor=payload.source_agent,
                actor_kind="system", message="Alert opened",
            )
    return row


# ── Lifecycle transitions ─────────────────────────────────────────────
async def acknowledge(uid: str, *, actor: str | None, actor_kind: str, note: str | None) -> dict[str, Any] | None:
    if await store.get_alert(uid) is None:
        return None
    row = await store.update_fields(uid, {
        "status": Status.acknowledged.value,
        "stage": Stage.acknowledged.value,
        "acknowledged_at": _now(),
        "acknowledged_by": actor,
    })
    await store.add_event(uid, action=Stage.acknowledged.value, actor=actor,
                          actor_kind=actor_kind, message=note or "Acknowledged")
    return row


async def resolve(uid: str, *, actor: str | None, actor_kind: str, note: str | None) -> dict[str, Any] | None:
    if await store.get_alert(uid) is None:
        return None
    row = await store.update_fields(uid, {
        "status": Status.resolved.value,
        "stage": Stage.resolved.value,
        "resolved_at": _now(),
        "resolved_by": actor,
    })
    await store.add_event(uid, action=Stage.resolved.value, actor=actor,
                          actor_kind=actor_kind, message=note or "Resolved")
    return row


async def dismiss(uid: str, *, actor: str | None, actor_kind: str, note: str | None) -> dict[str, Any] | None:
    if await store.get_alert(uid) is None:
        return None
    row = await store.update_fields(uid, {"status": Status.dismissed.value})
    await store.add_event(uid, action="dismissed", actor=actor,
                          actor_kind=actor_kind, message=note or "Dismissed")
    return row


async def assign(uid: str, *, owner_team: str | None, on_call: str | None,
                 actor: str | None, actor_kind: str) -> dict[str, Any] | None:
    cur = await store.get_alert(uid)
    if cur is None:
        return None
    ownership = dict(cur.get("ownership") or {})
    if owner_team is not None:
        ownership["owner_team"] = owner_team
    if on_call is not None:
        ownership["on_call"] = on_call
    row = await store.update_fields(uid, {"ownership": ownership, "stage": Stage.assigned.value})
    msg = "Assigned" + (f" to {on_call}" if on_call else "")
    await store.add_event(uid, action=Stage.assigned.value, actor=actor,
                          actor_kind=actor_kind, message=msg, meta=ownership)
    return row


async def add_note(uid: str, *, actor: str | None, actor_kind: str, action: str, message: str) -> dict[str, Any] | None:
    if await store.get_alert(uid) is None:
        return None
    return await store.add_event(uid, action=action, actor=actor,
                                 actor_kind=actor_kind, message=message)


async def toggle_runbook_step(uid: str, step_id: int, done: bool) -> dict[str, Any] | None:
    cur = await store.get_alert(uid)
    if cur is None:
        return None
    rem = dict(cur.get("remediation") or {})
    steps = list(rem.get("runbook_steps") or [])
    found = False
    for s in steps:
        if int(s.get("id", -1)) == step_id:
            s["done"] = done
            found = True
    if not found:
        return cur
    rem["runbook_steps"] = steps
    return await store.update_fields(uid, {"remediation": rem})


# ── Scan (run detectors → persist) ────────────────────────────────────
async def run_scan(*, collection: str | None, types: list[AlertType] | None) -> dict[str, Any]:
    drafts = await detectors.run_detectors(collection=collection, types=types)
    created = 0
    deduped = 0
    uids: list[str] = []
    for draft in drafts:
        row = await create_alert(draft)
        uids.append(row["uid"])
        if int(row.get("occurrences", 1)) == 1:
            created += 1
        else:
            deduped += 1
    return {"drafts": len(drafts), "created": created, "deduped": deduped, "uids": uids}


# ── SLA + lifecycle assembly ──────────────────────────────────────────
def _sla_state(first_seen: str | None, sla_seconds: int | None,
               done_at: str | None) -> dict[str, Any]:
    start = _parse_iso(first_seen)
    if start is None or not sla_seconds:
        return {"sla_seconds": sla_seconds, "elapsed_seconds": None,
                "remaining_seconds": None, "state": "n/a", "deadline": None}
    deadline = start + timedelta(seconds=sla_seconds)
    done = _parse_iso(done_at)
    if done is not None:
        elapsed = int((done - start).total_seconds())
        state = "met" if elapsed <= sla_seconds else "breached"
        remaining = sla_seconds - elapsed
    else:
        elapsed = int((_now() - start).total_seconds())
        remaining = sla_seconds - elapsed
        state = "on_track" if remaining >= 0 else "breached"
    return {
        "sla_seconds": sla_seconds,
        "elapsed_seconds": elapsed,
        "remaining_seconds": remaining,
        "state": state,
        "deadline": deadline.astimezone(timezone.utc).isoformat(timespec="seconds"),
    }


def _build_sla(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "acknowledge": _sla_state(
            record.get("first_seen"), record.get("ack_sla_seconds"),
            record.get("acknowledged_at"),
        ),
        "resolve": _sla_state(
            record.get("first_seen"), record.get("resolve_sla_seconds"),
            record.get("resolved_at"),
        ),
    }


def _build_lifecycle(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    first_by_action: dict[str, dict[str, Any]] = {}
    for ev in events:
        action = ev.get("action")
        if action and action not in first_by_action:
            first_by_action[action] = ev
    out: list[dict[str, Any]] = []
    for stage in STAGE_ORDER:
        ev = first_by_action.get(stage)
        out.append({
            "stage": stage,
            "reached": ev is not None,
            "at": ev.get("ts") if ev else None,
            "actor": ev.get("actor") if ev else None,
        })
    return out


# ── Response shaping ──────────────────────────────────────────────────
def to_list_item(r: dict[str, Any]) -> dict[str, Any]:
    return {
        "uid": r["uid"],
        "title": r.get("title"),
        "type": r.get("type"),
        "type_label": TYPE_LABELS.get(r.get("type"), r.get("type")),
        "severity": r.get("severity"),
        "priority": r.get("priority"),
        "status": r.get("status"),
        "source_agent": r.get("source_agent"),
        "collection": r.get("collection"),
        "category": r.get("category") or "alert",
        "collection_name": r.get("collection_name"),
        "dataset_id": r.get("dataset_id"),
        "detected_at": r.get("first_seen"),
        "occurrences": int(r.get("occurrences", 1)),
    }


def _related_from_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Shape sibling alert rows into the RelatedAlert contract."""
    return [
        {"uid": r["uid"], "title": r.get("title"), "detected_at": r.get("first_seen")}
        for r in rows
    ]


def to_detail(
    r: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    related: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    d = to_list_item(r)
    # Explicitly-stored related alerts (e.g. seeded) win; otherwise fall back
    # to correlation-resolved siblings passed in by the caller.
    related_alerts = r.get("related_alerts") or related or []
    d.update({
        "fingerprint": r.get("fingerprint"),
        "correlation_id": r.get("correlation_id"),
        "sub_type": r.get("sub_type"),
        "detector_rule": r.get("detector_rule"),
        "environment": r.get("environment"),
        "region": r.get("region"),
        "tenant": r.get("tenant"),
        "document": r.get("document"),
        "document_pk": r.get("document_pk"),
        "docset_id": r.get("docset_id"),
        "definition_id": r.get("definition_id"),
        "chunks": r.get("chunks"),
        "ai_summary": r.get("ai_summary"),
        "customer_facing": r.get("customer_facing", False),
        "blast_radius_queries": r.get("blast_radius_queries"),
        "agents_affected": r.get("agents_affected"),
        "users_impacted": r.get("users_impacted"),
        "first_seen": r.get("first_seen"),
        "last_seen": r.get("last_seen"),
        "acknowledged_at": r.get("acknowledged_at"),
        "acknowledged_by": r.get("acknowledged_by"),
        "resolved_at": r.get("resolved_at"),
        "resolved_by": r.get("resolved_by"),
        "key_signals": r.get("key_signals") or [],
        "ownership": r.get("ownership") or {},
        "rca": r.get("rca") or {},
        "remediation": r.get("remediation") or {},
        "related_alerts": related_alerts,
        "tags": r.get("tags") or [],
        "sla": _build_sla(r),
        "lifecycle": _build_lifecycle(events),
    })
    return d


async def detail_with_related(r: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    """``to_detail`` plus correlation-resolved related alerts.

    When an alert carries no explicit ``related_alerts`` but has a
    ``correlation_id``, surface its sibling alerts (same correlation) so the
    detail panel's "Related alerts" section is populated for live detectors.
    """
    related: list[dict[str, Any]] | None = None
    if not (r.get("related_alerts")) and r.get("correlation_id"):
        siblings = await store.list_by_correlation(
            r["correlation_id"], exclude_uid=r.get("uid")
        )
        related = _related_from_rows(siblings)
    return to_detail(r, events, related=related)


async def summary_with_cards() -> dict[str, Any]:
    """Counts + best-effort risk %s for the four dashboard cards.

    ``hallucination_risk_pct`` is the average of any embedded
    ``hallucination rate`` key-signal across OPEN hallucination alerts (None
    if none carry it). ``stale_content_pct`` is the share of OPEN alerts that
    are stale-content. These are advisory; the canonical freshness % lives in
    ``/api/v1/metrics``.
    """
    base = await store.summary()
    open_alerts = base["open_alerts"]
    by_type = base["by_type"]

    # hallucination risk: mean of embedded "hallucination rate" signals.
    hallu_rows = await store.list_alerts(type_=AlertType.hallucination.value, status=Status.open.value, limit=1000)
    rates: list[float] = []
    for r in hallu_rows:
        for sig in (r.get("key_signals") or []):
            if "hallucination" in str(sig.get("label", "")).lower():
                val = str(sig.get("value", "")).replace("%", "").strip()
                try:
                    rates.append(float(val))
                except ValueError:
                    pass
    hallucination_risk = round(sum(rates) / len(rates), 1) if rates else None

    stale_open = by_type.get(AlertType.stale_content.value, 0)
    stale_pct = round(100.0 * stale_open / open_alerts, 1) if open_alerts else None

    return {
        "cards": {
            "open_alerts": open_alerts,
            "hallucination_risk_pct": hallucination_risk,
            "pii_detections": base["pii_detections"],
            "stale_content_pct": stale_pct,
        },
        "total": base["total"],
        "by_type": by_type,
        "by_severity": base["by_severity"],
        "by_status": base["by_status"],
    }
