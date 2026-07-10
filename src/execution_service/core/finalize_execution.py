"""
Finalize an execution run — sync results to JourneyStoreWorkflow and revert/complete.

Called from the execution workflow activity (durable) and from the SSE stream
(best-effort). Safe to invoke more than once for the same run.
"""

from __future__ import annotations

import logging
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from execution_service.core.temporal_client import ExecutionServiceTemporalClient

logger = logging.getLogger(__name__)


def count_successful_steps(step_results: dict[str, dict[str, Any]]) -> int:
    """Count distinct steps with status=success in the merged result map."""
    return sum(
        1 for result in step_results.values() if result.get("status") == "success"
    )


def count_failed_steps(step_results: dict[str, dict[str, Any]]) -> int:
    return sum(
        1 for result in step_results.values() if result.get("status") == "failed"
    )


def count_skipped_steps(step_results: dict[str, dict[str, Any]]) -> int:
    return sum(
        1 for result in step_results.values() if result.get("status") == "skipped"
    )


async def finalize_execution_run(
    client: ExecutionServiceTemporalClient,
    *,
    tenant_id: str,
    journey_id: str,
    exec_status: str,
    step_results: dict[str, dict[str, Any]],
    current_step: str | None,
    plan_total_steps: int,
) -> dict[str, Any]:
    """
    Sync step results and execution counters to the journey store workflow,
    then revert to APPROVED (partial/failed) or mark COMPLETE (all steps done).

    Uses the merged step_results map (prior runs + this run) as the source of
    truth for progress — avoids double-counting when the same step is re-run.
    """
    successful_count = count_successful_steps(step_results)
    failed_count = count_failed_steps(step_results)
    skipped_count = count_skipped_steps(step_results)

    try:
        await client.sync_execution_state(
            tenant_id=tenant_id,
            journey_id=journey_id,
            state={
                "current_step": current_step,
                "steps_completed": successful_count,
                "steps_failed": failed_count,
                "steps_skipped": skipped_count,
                "total_steps": plan_total_steps,
            },
        )
        logger.info(
            "Synced execution state to store for %s: "
            "successful=%d/%d failed=%d skipped=%d",
            journey_id,
            successful_count,
            plan_total_steps,
            failed_count,
            skipped_count,
        )
    except Exception as e:
        logger.warning("Failed to sync execution state for %s: %s", journey_id, e)

    if step_results:
        try:
            await client.sync_step_results(
                tenant_id=tenant_id,
                journey_id=journey_id,
                step_results=step_results,
            )
            logger.info(
                "Synced %d step results to store for %s",
                len(step_results),
                journey_id,
            )
        except Exception as e:
            logger.warning("Failed to sync step results for %s: %s", journey_id, e)

    all_steps_succeeded = (
        exec_status == "success"
        and plan_total_steps > 0
        and successful_count == plan_total_steps
        and failed_count == 0
    )

    final_status = "COMPLETE" if all_steps_succeeded else "APPROVED"
    try:
        if all_steps_succeeded:
            await client.complete_planning(tenant_id=tenant_id, journey_id=journey_id)
            logger.info(
                "Journey %s fully completed (%d/%d steps)",
                journey_id,
                successful_count,
                plan_total_steps,
            )
        else:
            await client.revert_to_approved(tenant_id=tenant_id, journey_id=journey_id)
            logger.info(
                "Journey %s reverted to APPROVED "
                "(exec_status=%s, successful=%d/%d)",
                journey_id,
                exec_status,
                successful_count,
                plan_total_steps,
            )
    except Exception as e:
        logger.warning("Failed to finalize journey %s: %s", journey_id, e)

    return {
        "journey_id": journey_id,
        "final_status": final_status,
        "successful_count": successful_count,
        "plan_total_steps": plan_total_steps,
        "all_steps_succeeded": all_steps_succeeded,
    }


def journey_id_from_exec_workflow_id(exec_workflow_id: str) -> str | None:
    """Parse journey id from exec-{tenant_id}-{journey_id} workflow id."""
    if exec_workflow_id.startswith("exec-"):
        parts = exec_workflow_id.split("-", 2)
        if len(parts) == 3:
            return parts[2]
    return None
