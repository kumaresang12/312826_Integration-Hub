"""
Execute router — POST /v1/journeys/{journey_id}/execute/stream

Starts execution of a journey and returns an SSE event stream.
Supports full journey, phase-filtered, or step-filtered execution.
"""

import asyncio
import json
import logging
from typing import Any

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Body, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse

from execution_service.models.requests import ExecuteJourneyRequest
from execution_service.routers.journeys import _get_journey_store
from execution_service.core.temporal_client import (
    DEFAULT_QUERY_EVENT_BATCH_SIZE,
    ExecutionServiceTemporalClient,
)
from execution_service.executor.models import StepEvent
from execution_service.executor.event_formatter import format_step_event_as_sse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["execute"])

# Module-level singleton — set by app.py
_execution_client: ExecutionServiceTemporalClient | None = None


def set_execution_client(client: ExecutionServiceTemporalClient) -> None:
    global _execution_client
    _execution_client = client


def _get_execution_client() -> ExecutionServiceTemporalClient:
    if _execution_client is None:
        raise HTTPException(
            status_code=503,
            detail="Temporal executor is not available.",
        )
    return _execution_client


def _get_last_event_index(events: list[dict[str, Any]], fallback_index: int) -> int:
    if not events:
        return fallback_index

    last_event_index = events[-1].get("event_index")
    if isinstance(last_event_index, int):
        return last_event_index

    return fallback_index + len(events)


async def _drain_execution_events(
    client: ExecutionServiceTemporalClient,
    workflow_id: str,
    after_event_index: int,
    limit: int = DEFAULT_QUERY_EVENT_BATCH_SIZE,
) -> tuple[list[dict[str, Any]], int]:
    events: list[dict[str, Any]] = []
    last_event_index = after_event_index

    while True:
        batch = await client.query_execution_events(
            workflow_id,
            after_event_index=last_event_index,
            limit=limit,
        )
        if not batch:
            return events, last_event_index

        events.extend(batch)
        last_event_index = _get_last_event_index(batch, last_event_index)

        if len(batch) < limit:
            return events, last_event_index


@router.post("/{journey_id}/execute/stream")
async def execute_journey_stream(
    journey_id: str,
    request: ExecuteJourneyRequest | None = Body(None),
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
):
    """
    Execute a journey with real-time SSE event streaming.

    Supports:
    - Full execution (empty body)
    - Phase-filtered (phase_ids)
    - Step-filtered (step_ids)
    """
    store = _get_journey_store()
    client = _get_execution_client()

    # Verify journey state allows execution
    try:
        state = await store.get_journey_state(tenant_id, journey_id)
        current_status = state.get("status", "")
        if current_status == "COMPLETE":
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is fully completed. "
                "No further execution allowed.",
            )
        if current_status == "running":
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is already running.",
            )
        if current_status not in ("APPROVED",):
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is in '{current_status}' state. "
                "Plan must be approved before execution.",
            )
    except HTTPException:
        raise
    except Exception:
        pass  # If state query fails, let it proceed and fail naturally

    # Fetch stored payload
    try:
        payload_data = await store.get_journey_payload(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    payload = payload_data.get("payload", {})
    if not payload:
        raise HTTPException(
            status_code=409,
            detail=f"Journey {journey_id} has no stored payload.",
        )

    # Build step selection from request
    step_selection: dict[str, Any] | None = None
    if request:
        if request.phase_ids or request.step_ids:
            step_selection = {
                "phases": request.phase_ids or [],
                "step_ids": request.step_ids or [],
            }

    # Normalize stored payload — PlanNormalizer handles both phases and matches formats
    from execution_service.executor.normalizer import PlanNormalizer

    normalizer = PlanNormalizer()
    plan = normalizer.normalize(payload)
    plan_dict = plan.model_dump()

    # Start execution workflow
    exec_workflow_id = await client.start_execution(
        tenant_id=tenant_id,
        journey_id=journey_id,
        plan_dict=plan_dict,
        step_selection=step_selection,
        user_token=token_claims.token_str if token_claims else None,
    )

    # Stream events via SSE polling with proper formatting
    async def event_stream():
        """Poll execution workflow for events, format as canonical SSE, and emit."""
        last_event_index = -1
        terminal_states = {"success", "failed", "cancelled"}

        while True:
            await asyncio.sleep(2)

            events, last_event_index = await _drain_execution_events(
                client,
                exec_workflow_id,
                last_event_index,
            )
            for event in events:
                sse_str = _format_event(event, tenant_id)
                yield sse_str

            status = await client.query_execution_status(exec_workflow_id)
            current_status = status.get("status", "running")

            if current_status in terminal_states:
                # Final poll to catch any remaining events
                final_events, last_event_index = await _drain_execution_events(
                    client,
                    exec_workflow_id,
                    last_event_index,
                )
                for event in final_events:
                    sse_str = _format_event(event, tenant_id)
                    yield sse_str

                # Sync final execution counters to store workflow cumulatively.
                # Read existing store counts first so partial executions accumulate
                # rather than overwrite (e.g. two 1-step runs → total 2 completed).
                try:
                    existing_state = await store.get_journey_state(
                        tenant_id=tenant_id, journey_id=journey_id
                    )
                except Exception:
                    existing_state = {}

                exec_completed = status.get("steps_completed", 0)
                exec_failed = status.get("steps_failed", 0)
                exec_skipped = status.get("steps_skipped", 0)
                cumulative_completed = (
                    existing_state.get("steps_completed", 0) + exec_completed
                )
                cumulative_failed = existing_state.get("steps_failed", 0) + exec_failed
                cumulative_skipped = (
                    existing_state.get("steps_skipped", 0) + exec_skipped
                )
                plan_total_steps = len(plan_dict.get("steps", []))

                try:
                    await client.sync_execution_state(
                        tenant_id=tenant_id,
                        journey_id=journey_id,
                        state={
                            "current_step": status.get("current_step"),
                            "steps_completed": cumulative_completed,
                            "steps_failed": cumulative_failed,
                            "steps_skipped": cumulative_skipped,
                            "total_steps": plan_total_steps,
                        },
                    )
                    logger.info(
                        f"Synced execution state to store for {journey_id}: "
                        f"cumulative completed={cumulative_completed}/{plan_total_steps}"
                    )
                except Exception as e:
                    logger.warning(
                        f"Failed to sync execution state for {journey_id}: {e}"
                    )

                # Sync step results from execution workflow to store workflow
                try:
                    step_results = await client.query_execution_step_results(
                        exec_workflow_id
                    )
                    if step_results:
                        await client.sync_step_results(
                            tenant_id=tenant_id,
                            journey_id=journey_id,
                            step_results=step_results,
                        )
                        logger.info(
                            f"Synced {len(step_results)} step results to store for {journey_id}"
                        )
                except Exception as e:
                    logger.warning(f"Failed to sync step results for {journey_id}: {e}")

                # Determine if ALL plan steps are now complete across all runs.
                # Use cumulative count — works for both single full runs and
                # multiple partial runs that together cover all steps.
                all_steps_succeeded = (
                    current_status == "success"
                    and cumulative_completed == plan_total_steps
                    and plan_total_steps > 0
                    and cumulative_failed == 0
                )

                # Transition store workflow based on outcome
                try:
                    if all_steps_succeeded:
                        # Full journey executed successfully — mark as COMPLETE (terminal)
                        await client.complete_planning(
                            tenant_id=tenant_id,
                            journey_id=journey_id,
                        )
                        logger.info(
                            f"Journey {journey_id} fully completed "
                            f"({cumulative_completed}/{plan_total_steps} steps)"
                        )
                    else:
                        # Partial execution, failed, or cancelled — revert to APPROVED
                        # so the journey can be re-executed or updated.
                        await client.revert_to_approved(
                            tenant_id=tenant_id,
                            journey_id=journey_id,
                        )
                        logger.info(
                            f"Journey {journey_id} reverted to APPROVED "
                            f"(status={current_status}, "
                            f"cumulative_completed={cumulative_completed}/{plan_total_steps})"
                        )
                except Exception as e:
                    logger.warning(f"Failed to finalize journey {journey_id}: {e}")
                break

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def _format_event(event: dict[str, Any], tenant_id: str) -> str:
    """
    Format a workflow event dict as a canonical SSE event string.

    Reconstructs a StepEvent from the serialized dict and passes it through
    the shared event_formatter for byte-identical output to the local executor.
    Falls back to raw JSON for events that cannot be deserialized.
    """
    try:
        step_event = StepEvent.model_validate(event)
        return format_step_event_as_sse(step_event, tenant_id)
    except Exception:
        safe = {k: v for k, v in event.items() if k != "event_index"}
        return f"data: {json.dumps(safe)}\n\n"
