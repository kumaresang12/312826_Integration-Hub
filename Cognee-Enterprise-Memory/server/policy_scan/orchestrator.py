"""Collection policy scan — delegates to Stage-1 pipeline + Policy Engine /v1/scan."""
from __future__ import annotations

import logging
from typing import Any, Literal

from ..config import settings
from ..policy_client import PolicyEngineError
from ..policy_pipeline import run_collection_scan

logger = logging.getLogger(__name__)

Stage = Literal["upload", "ingestion", "retrieval", "generation"]


async def run_collection_policy_scan(
    collection_name: str,
    rec: dict[str, Any],
    *,
    stages: list[Stage] | None = None,
    incremental: bool = True,
    force: bool = False,
) -> dict[str, Any]:
    if not settings.policy_engine_enabled:
        raise PolicyEngineError("EM_POLICY_ENGINE_ENABLED is false")

    bindings = rec.get("policy_bindings") or []
    if not bindings:
        return {
            "scan_run_id": None,
            "collection": collection_name,
            "error": "no policy bindings on collection",
            "stages_run": [],
            "skipped_stages": {},
            "files_scanned": 0,
            "files_skipped": 0,
            "policies_evaluated": 0,
            "alerts_created": 0,
            "alerts_deduped": 0,
            "alert_uids": [],
            "aggregate_actions": {},
            "message": "No policies attached.",
        }

    requested = set(stages or [])

    try:
        result = await run_collection_scan(
            collection_name,
            rec,
            incremental=incremental,
            force=force,
        )
    except PolicyEngineError:
        raise

    stages_run: list[str] = []
    skipped: dict[str, str] = {}
    policies_evaluated = 0
    aggregate_actions: dict[str, str] = {}

    for phase in result.phases:
        if phase.skipped_reason:
            skipped[phase.stage] = phase.skipped_reason
        else:
            if requested and phase.stage not in requested:
                continue
            stages_run.append(phase.stage)
            aggregate_actions[phase.stage] = phase.aggregate_action
            policies_evaluated += len(phase.results)

    return {
        "scan_run_id": result.scan_run_id,
        "collection": collection_name,
        "stages_run": stages_run,
        "skipped_stages": skipped,
        "files_scanned": result.files_scanned,
        "files_skipped": result.files_skipped,
        "policies_evaluated": policies_evaluated,
        "alerts_created": result.alerts_created,
        "alerts_deduped": result.alerts_deduped,
        "alert_uids": result.alert_uids,
        "aggregate_actions": aggregate_actions,
        "needs_vector_pipeline": result.needs_vector_pipeline,
        "message": result.message,
    }
