"""Postgres persistence for the alerts module.

Reuses the shared asyncpg pool + ``em`` schema created by
``server.store.init_store`` (same DB as upstream Cognee, dedicated schema).
Two tables:

* ``em_alerts``        — one row per alert (core columns + JSONB for the
  rich nested blocks: key signals, ownership, RCA, remediation, related).
* ``em_alert_events``  — append-only activity log + lifecycle transitions.

Dedup: a partial UNIQUE index on ``fingerprint`` lets repeated detections
collapse onto one row (bumping ``occurrences`` / ``last_seen``) instead of
spamming new alerts.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from .. import store as base_store

logger = logging.getLogger(__name__)

_ALERTS = '"em".em_alerts'
_EVENTS = '"em".em_alert_events'

# JSONB-typed columns (serialised on write, parsed on read).
_JSONB_COLS = {"key_signals", "ownership", "rca", "remediation", "related_alerts", "tags"}

# Full ordered column list for inserts/reads.
_COLS = [
    "uid", "fingerprint", "correlation_id", "title", "type", "sub_type",
    "detector_rule", "severity", "priority", "status", "stage", "source_agent",
    "environment", "region", "tenant", "collection", "document", "chunks",
    "ai_summary", "customer_facing", "blast_radius_queries", "agents_affected",
    "users_impacted", "ack_sla_seconds", "resolve_sla_seconds",
    "key_signals", "ownership", "rca", "remediation", "related_alerts", "tags",
    "occurrences", "first_seen", "last_seen",
    "acknowledged_at", "acknowledged_by", "resolved_at", "resolved_by",
    "created_at", "updated_at",
]

_TS_COLS = {
    "first_seen", "last_seen", "acknowledged_at", "resolved_at",
    "created_at", "updated_at",
}

_SCHEMA_SQL = """
CREATE SEQUENCE IF NOT EXISTS {schema}.em_alert_seq;

CREATE TABLE IF NOT EXISTS {schema}.em_alerts (
    uid                  TEXT PRIMARY KEY,
    fingerprint          TEXT,
    correlation_id       TEXT,
    title                TEXT NOT NULL,
    type                 TEXT NOT NULL,
    sub_type             TEXT,
    detector_rule        TEXT,
    severity             TEXT NOT NULL DEFAULT 'medium',
    priority             TEXT,
    status               TEXT NOT NULL DEFAULT 'open',
    stage                TEXT NOT NULL DEFAULT 'opened',
    source_agent         TEXT,
    environment          TEXT,
    region               TEXT,
    tenant               TEXT,
    collection           TEXT,
    document             TEXT,
    chunks               INTEGER,
    ai_summary           TEXT,
    customer_facing      BOOLEAN NOT NULL DEFAULT false,
    blast_radius_queries INTEGER,
    agents_affected      INTEGER,
    users_impacted       INTEGER,
    ack_sla_seconds      INTEGER,
    resolve_sla_seconds  INTEGER,
    key_signals          JSONB NOT NULL DEFAULT '[]'::jsonb,
    ownership            JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    rca                  JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    remediation          JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    related_alerts       JSONB NOT NULL DEFAULT '[]'::jsonb,
    tags                 JSONB NOT NULL DEFAULT '[]'::jsonb,
    occurrences          INTEGER NOT NULL DEFAULT 1,
    first_seen           TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen            TIMESTAMPTZ NOT NULL DEFAULT now(),
    acknowledged_at      TIMESTAMPTZ,
    acknowledged_by      TEXT,
    resolved_at          TIMESTAMPTZ,
    resolved_by          TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS em_alerts_fingerprint_uq
    ON {schema}.em_alerts (fingerprint) WHERE fingerprint IS NOT NULL;
CREATE INDEX IF NOT EXISTS em_alerts_status_idx     ON {schema}.em_alerts (status);
CREATE INDEX IF NOT EXISTS em_alerts_type_idx       ON {schema}.em_alerts (type);
CREATE INDEX IF NOT EXISTS em_alerts_collection_idx ON {schema}.em_alerts (collection);
CREATE INDEX IF NOT EXISTS em_alerts_detected_idx   ON {schema}.em_alerts (first_seen DESC);

CREATE TABLE IF NOT EXISTS {schema}.em_alert_events (
    id          BIGSERIAL PRIMARY KEY,
    alert_uid   TEXT NOT NULL REFERENCES {schema}.em_alerts(uid) ON DELETE CASCADE,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor       TEXT,
    actor_kind  TEXT NOT NULL DEFAULT 'system',
    action      TEXT NOT NULL,
    message     TEXT,
    meta        JSONB NOT NULL DEFAULT '{{}}'::jsonb
);
CREATE INDEX IF NOT EXISTS em_alert_events_alert_idx ON {schema}.em_alert_events (alert_uid, ts);
"""


def _utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _row_to_dict(row: Any) -> dict[str, Any]:
    d = dict(row)
    for k in _JSONB_COLS:
        v = d.get(k)
        if isinstance(v, str):
            try:
                d[k] = json.loads(v)
            except ValueError:
                d[k] = [] if k in ("key_signals", "related_alerts", "tags") else {}
    for k in _TS_COLS:
        if k in d:
            d[k] = _utc_iso(d.get(k))
    return d


async def init_alerts_store() -> None:
    """Create alert tables/sequence/indexes in the shared ``em`` schema."""
    pool = base_store.get_pool()
    schema = f'"{base_store.get_schema()}"'
    async with pool.acquire() as conn:
        await conn.execute(_SCHEMA_SQL.format(schema=schema))
    logger.info("alerts store ready (%s)", _ALERTS)


# ── Writes ────────────────────────────────────────────────────────────
async def insert_alert(record: dict[str, Any]) -> dict[str, Any]:
    """Insert an alert, or dedup on ``fingerprint``.

    When a row with the same non-null fingerprint exists, this bumps
    ``occurrences`` and ``last_seen`` and returns the existing (updated)
    row instead of inserting a duplicate.
    """
    pool = base_store.get_pool()

    # Allocate a uid if the caller didn't supply one.
    rec = dict(record)
    cols = [c for c in _COLS if c in rec]
    needs_uid = not rec.get("uid")
    if needs_uid:
        cols = [c for c in cols if c != "uid"]

    placeholders: list[str] = []
    values: list[Any] = []
    for c in cols:
        v = rec[c]
        if c in _JSONB_COLS:
            placeholders.append(f"${len(values) + 1}::jsonb")
            values.append(json.dumps(v if v is not None else ([] if c in ("key_signals", "related_alerts", "tags") else {})))
        else:
            placeholders.append(f"${len(values) + 1}")
            values.append(v)

    uid_expr = "'AL-' || lpad(nextval('\"em\".em_alert_seq')::text, 6, '0')"
    insert_cols = (["uid"] if needs_uid else []) + cols
    insert_vals = ([uid_expr] if needs_uid else []) + placeholders

    sql = f"""
        INSERT INTO {_ALERTS} ({", ".join(insert_cols)})
        VALUES ({", ".join(insert_vals)})
        ON CONFLICT (fingerprint) WHERE fingerprint IS NOT NULL
        DO UPDATE SET
            occurrences = {_ALERTS.split('.')[-1]}.occurrences + 1,
            last_seen   = EXCLUDED.last_seen,
            updated_at  = now()
        RETURNING *
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(sql, *values)
    return _row_to_dict(row)


async def update_fields(uid: str, patch: dict[str, Any]) -> dict[str, Any] | None:
    """Generic column patch (JSONB columns serialised). Always bumps updated_at."""
    pool = base_store.get_pool()
    sets: list[str] = []
    values: list[Any] = []
    for k, v in patch.items():
        if k not in _COLS:
            continue
        if k in _JSONB_COLS:
            sets.append(f"{k} = ${len(values) + 1}::jsonb")
            values.append(json.dumps(v))
        else:
            sets.append(f"{k} = ${len(values) + 1}")
            values.append(v)
    if not sets:
        return await get_alert(uid)
    sets.append("updated_at = now()")
    values.append(uid)
    sql = f"UPDATE {_ALERTS} SET {', '.join(sets)} WHERE uid = ${len(values)} RETURNING *"
    async with pool.acquire() as conn:
        row = await conn.fetchrow(sql, *values)
    return _row_to_dict(row) if row else None


async def add_event(
    uid: str,
    *,
    action: str,
    actor: str | None = None,
    actor_kind: str = "system",
    message: str | None = None,
    meta: dict[str, Any] | None = None,
    ts: datetime | None = None,
) -> dict[str, Any]:
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        if ts is not None:
            row = await conn.fetchrow(
                f"""INSERT INTO {_EVENTS} (alert_uid, actor, actor_kind, action, message, meta, ts)
                    VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7) RETURNING *""",
                uid, actor, actor_kind, action, message, json.dumps(meta or {}), ts,
            )
        else:
            row = await conn.fetchrow(
                f"""INSERT INTO {_EVENTS} (alert_uid, actor, actor_kind, action, message, meta)
                    VALUES ($1, $2, $3, $4, $5, $6::jsonb) RETURNING *""",
                uid, actor, actor_kind, action, message, json.dumps(meta or {}),
            )
    d = dict(row)
    d["ts"] = _utc_iso(d.get("ts"))
    if isinstance(d.get("meta"), str):
        try:
            d["meta"] = json.loads(d["meta"])
        except ValueError:
            d["meta"] = {}
    return d


# ── Reads ─────────────────────────────────────────────────────────────
async def get_alert(uid: str) -> dict[str, Any] | None:
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(f"SELECT * FROM {_ALERTS} WHERE uid = $1", uid)
    return _row_to_dict(row) if row else None


async def list_alerts(
    *,
    type_: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    source: str | None = None,
    collection: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, Any]]:
    pool = base_store.get_pool()
    where: list[str] = []
    values: list[Any] = []
    if type_:
        where.append(f"type = ${len(values) + 1}"); values.append(type_)
    if severity:
        where.append(f"severity = ${len(values) + 1}"); values.append(severity)
    if status:
        where.append(f"status = ${len(values) + 1}"); values.append(status)
    if collection:
        where.append(f"collection = ${len(values) + 1}"); values.append(collection)
    if source:
        where.append(f"source_agent ILIKE ${len(values) + 1}"); values.append(f"%{source}%")
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    values.append(max(1, min(1000, limit)))
    values.append(max(0, offset))
    sql = (
        f"SELECT * FROM {_ALERTS}{clause} "
        f"ORDER BY first_seen DESC LIMIT ${len(values) - 1} OFFSET ${len(values)}"
    )
    async with pool.acquire() as conn:
        rows = await conn.fetch(sql, *values)
    return [_row_to_dict(r) for r in rows]


async def list_by_correlation(
    correlation_id: str, *, exclude_uid: str | None = None, limit: int = 20,
) -> list[dict[str, Any]]:
    """Sibling alerts sharing a ``correlation_id`` (newest first).

    Used to surface *related alerts* in the detail view without the detector
    having to know sibling uids at creation time.
    """
    if not correlation_id:
        return []
    pool = base_store.get_pool()
    values: list[Any] = [correlation_id]
    where = "correlation_id = $1"
    if exclude_uid:
        where += " AND uid <> $2"
        values.append(exclude_uid)
    values.append(max(1, min(100, limit)))
    sql = (
        f"SELECT * FROM {_ALERTS} WHERE {where} "
        f"ORDER BY first_seen DESC LIMIT ${len(values)}"
    )
    async with pool.acquire() as conn:
        rows = await conn.fetch(sql, *values)
    return [_row_to_dict(r) for r in rows]


async def count_open_blocking_alerts_for_collection(collection: str) -> int:
    """Open alerts with Block policy action (Flag/PII allow-category alerts excluded)."""
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT COUNT(*)::int AS n FROM {_ALERTS} "
            f"WHERE collection = $1 AND status = 'open' "
            f"AND (tags @> '[\"blocking\"]'::jsonb OR title ILIKE '%blocked at upload%')",
            collection,
        )
    return int(row["n"]) if row else 0


async def count_open_alerts_for_collection(collection: str) -> int:
    """Open alerts scoped to a collection (used to gate cognify)."""
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT COUNT(*)::int AS n FROM {_ALERTS} "
            f"WHERE collection = $1 AND status = 'open'",
            collection,
        )
    return int(row["n"]) if row else 0


async def list_events(uid: str, *, actor_kind: str | None = None) -> list[dict[str, Any]]:
    pool = base_store.get_pool()
    where = "WHERE alert_uid = $1"
    values: list[Any] = [uid]
    if actor_kind:
        where += " AND actor_kind = $2"
        values.append(actor_kind)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"SELECT * FROM {_EVENTS} {where} ORDER BY ts ASC, id ASC", *values
        )
    out: list[dict[str, Any]] = []
    for r in rows:
        d = dict(r)
        d["ts"] = _utc_iso(d.get("ts"))
        if isinstance(d.get("meta"), str):
            try:
                d["meta"] = json.loads(d["meta"])
            except ValueError:
                d["meta"] = {}
        out.append(d)
    return out


async def summary() -> dict[str, Any]:
    """Counts + best-effort risk percentages for the dashboard cards."""
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        total = await conn.fetchval(f"SELECT count(*) FROM {_ALERTS}")
        by_type = await conn.fetch(
            f"SELECT type, count(*) AS c FROM {_ALERTS} GROUP BY type"
        )
        by_sev = await conn.fetch(
            f"SELECT severity, count(*) AS c FROM {_ALERTS} GROUP BY severity"
        )
        by_status = await conn.fetch(
            f"SELECT status, count(*) AS c FROM {_ALERTS} GROUP BY status"
        )
        open_alerts = await conn.fetchval(
            f"SELECT count(*) FROM {_ALERTS} WHERE status NOT IN ('resolved','dismissed')"
        )
        pii = await conn.fetchval(
            f"SELECT count(*) FROM {_ALERTS} "
            f"WHERE type = 'pii_flag' AND status NOT IN ('resolved','dismissed')"
        )
    return {
        "total": int(total or 0),
        "open_alerts": int(open_alerts or 0),
        "pii_detections": int(pii or 0),
        "by_type": {r["type"]: int(r["c"]) for r in by_type},
        "by_severity": {r["severity"]: int(r["c"]) for r in by_sev},
        "by_status": {r["status"]: int(r["c"]) for r in by_status},
    }


async def delete_all() -> int:
    """Wipe all alerts (used by the seed endpoint's reset option)."""
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        res = await conn.execute(f"DELETE FROM {_ALERTS}")
    try:
        return int(res.split()[-1])
    except (ValueError, IndexError):
        return 0
