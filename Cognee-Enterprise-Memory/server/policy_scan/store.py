"""Persistence for policy scan runs and per-file scan state."""
from __future__ import annotations

import json
import logging
import secrets
from datetime import datetime, timezone
from typing import Any

from .. import store as base_store

logger = logging.getLogger(__name__)

_RUNS = '"em".em_policy_scan_runs'
_STATE = '"em".em_policy_scan_state'
_RUN_PREFIX = "SCAN-"
_RUN_RETRIES = 20

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS {schema}.em_policy_scan_runs (
    run_id           TEXT PRIMARY KEY,
    collection_name  TEXT NOT NULL,
    stages           JSONB NOT NULL DEFAULT '[]'::jsonb,
    status           TEXT NOT NULL DEFAULT 'running',
    summary          JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at      TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS em_policy_scan_runs_collection_idx
    ON {schema}.em_policy_scan_runs (collection_name, started_at DESC);

CREATE TABLE IF NOT EXISTS {schema}.em_policy_scan_state (
    collection_name  TEXT NOT NULL,
    filename         TEXT NOT NULL,
    content_hash     TEXT NOT NULL,
    stages_done      JSONB NOT NULL DEFAULT '[]'::jsonb,
    last_scan_run_id TEXT,
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (collection_name, filename)
);
"""


def _new_run_id() -> str:
    return f"{_RUN_PREFIX}{secrets.randbelow(1_000_000):06d}"


def _utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


async def init_scan_store() -> None:
    pool = base_store.get_pool()
    schema = f'"{base_store.get_schema()}"'
    async with pool.acquire() as conn:
        await conn.execute(_SCHEMA_SQL.format(schema=schema))
    logger.info("policy scan store ready")


async def create_run(collection_name: str, stages: list[str]) -> dict[str, Any]:
    pool = base_store.get_pool()
    for _ in range(_RUN_RETRIES):
        run_id = _new_run_id()
        try:
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    f"""
                    INSERT INTO {_RUNS} (run_id, collection_name, stages, status)
                    VALUES ($1, $2, $3::jsonb, 'running')
                    RETURNING *
                    """,
                    run_id,
                    collection_name,
                    json.dumps(stages),
                )
            d = dict(row)
            d["stages"] = json.loads(d["stages"]) if isinstance(d["stages"], str) else d["stages"]
            d["started_at"] = _utc_iso(d.get("started_at"))
            d["finished_at"] = _utc_iso(d.get("finished_at"))
            return d
        except Exception as exc:
            if "em_policy_scan_runs_pkey" in str(exc).lower() or "run_id" in str(exc).lower():
                continue
            raise
    raise RuntimeError("could not allocate scan run id")


async def finish_run(run_id: str, *, status: str, summary: dict[str, Any]) -> None:
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            f"""
            UPDATE {_RUNS}
            SET status = $2, summary = $3::jsonb, finished_at = now()
            WHERE run_id = $1
            """,
            run_id,
            status,
            json.dumps(summary),
        )


async def get_scan_state(collection_name: str, filename: str) -> dict[str, Any] | None:
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT * FROM {_STATE} WHERE collection_name = $1 AND filename = $2",
            collection_name,
            filename,
        )
    if not row:
        return None
    d = dict(row)
    stages = d.get("stages_done")
    if isinstance(stages, str):
        d["stages_done"] = json.loads(stages)
    d["updated_at"] = _utc_iso(d.get("updated_at"))
    return d


async def clear_scan_state(collection_name: str, filenames: list[str]) -> int:
    """Drop per-file scan state so the named files are RE-scanned next run.

    Called on (re)upload: a re-uploaded file must be scanned again even if its
    bytes are identical. Files not listed keep their state, so genuinely-new
    uploads stay incremental (only the new/changed files are scanned).
    """
    if not filenames:
        return 0
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            f"DELETE FROM {_STATE} WHERE collection_name = $1 AND filename = ANY($2::text[])",
            collection_name,
            filenames,
        )
    try:
        return int(result.split()[-1])
    except (ValueError, IndexError):
        return 0


async def upsert_scan_state(
    collection_name: str,
    filename: str,
    content_hash: str,
    stage: str,
    run_id: str,
) -> None:
    pool = base_store.get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"SELECT stages_done FROM {_STATE} WHERE collection_name = $1 AND filename = $2",
            collection_name,
            filename,
        )
        stages: list[str] = []
        if row:
            raw = row["stages_done"]
            stages = json.loads(raw) if isinstance(raw, str) else list(raw or [])
        if stage not in stages:
            stages.append(stage)
        await conn.execute(
            f"""
            INSERT INTO {_STATE}
                (collection_name, filename, content_hash, stages_done, last_scan_run_id)
            VALUES ($1, $2, $3, $4::jsonb, $5)
            ON CONFLICT (collection_name, filename) DO UPDATE SET
                content_hash = EXCLUDED.content_hash,
                stages_done = EXCLUDED.stages_done,
                last_scan_run_id = EXCLUDED.last_scan_run_id,
                updated_at = now()
            """,
            collection_name,
            filename,
            content_hash,
            json.dumps(stages),
            run_id,
        )
