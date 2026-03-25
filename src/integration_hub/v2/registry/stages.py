"""Dynamic workflow stage cache backed by PostgreSQL."""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import asyncpg

_log = logging.getLogger(__name__)

_DEFAULT_STAGES: frozenset[str] = frozenset({"THINKING", "PLAN_READY", "APPROVED", "COMPLETE"})

_cached_stages: frozenset[str] = _DEFAULT_STAGES


async def load_stages_from_db(pool: asyncpg.Pool) -> None:
    """Populate the in-memory cache from the ``workflow_stages`` table."""
    global _cached_stages  # noqa: PLW0603
    row = await pool.fetchrow("SELECT stages FROM workflow_stages WHERE id = 1")
    if row and row["stages"]:
        stages = row["stages"]
        if isinstance(stages, list) and stages:
            _cached_stages = frozenset(stages)
            _log.info("Loaded %d workflow stages from DB", len(_cached_stages))
            return
    _cached_stages = _DEFAULT_STAGES
    _log.info("No persisted stages found; using defaults")


async def set_valid_stages(stages: list[str], pool: asyncpg.Pool | None = None) -> None:
    """Replace the cached valid stages and optionally persist to DB."""
    global _cached_stages  # noqa: PLW0603
    _cached_stages = frozenset(stages) if stages else _DEFAULT_STAGES

    if pool is not None:
        try:
            stages_json = json.dumps(list(stages))
            await pool.execute(
                """
                INSERT INTO workflow_stages (id, stages)
                VALUES (1, $1::jsonb)
                ON CONFLICT (id) DO UPDATE SET stages = EXCLUDED.stages
                """,
                stages_json,
            )
        except Exception:
            _log.exception("Failed to persist workflow stages to DB")


def get_valid_stages() -> frozenset[str]:
    """Return the current set of valid workflow stages."""
    return _cached_stages
