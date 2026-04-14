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
from execution_service.core.temporal_client import ExecutionServiceTemporalClient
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
    )

    # Stream events via SSE polling with proper formatting
    async def event_stream():
        """Poll execution workflow for events, format as canonical SSE, and emit."""
        seen_events = 0
        terminal_states = {"success", "failed", "cancelled"}

        while True:
            await asyncio.sleep(2)

            events = await client.query_execution_events(exec_workflow_id)
            new_events = events[seen_events:]
            for event in new_events:
                sse_str = _format_event(event, tenant_id)
                yield sse_str
            seen_events = len(events)

            status = await client.query_execution_status(exec_workflow_id)
            current_status = status.get("status", "running")

            if current_status in terminal_states:
                # Final poll to catch any remaining events
                final_events = await client.query_execution_events(exec_workflow_id)
                for event in final_events[seen_events:]:
                    sse_str = _format_event(event, tenant_id)
                    yield sse_str

                # Sync final execution counters to store workflow
                # NOTE: Do not sync terminal status here — let complete_planning
                # handle the terminal transition to avoid premature workflow exit.
                try:
                    await client.sync_execution_state(
                        tenant_id=tenant_id,
                        journey_id=journey_id,
                        state={
                            "current_step": status.get("current_step"),
                            "steps_completed": status.get("steps_completed", 0),
                            "steps_failed": status.get("steps_failed", 0),
                            "steps_skipped": status.get("steps_skipped", 0),
                            "total_steps": status.get("total_steps", 0),
                        },
                    )
                    logger.info(f"Synced execution state to store for {journey_id}")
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

                # Transition store workflow to terminal state
                try:
                    if current_status == "success":
                        await client.complete_planning(
                            tenant_id=tenant_id,
                            journey_id=journey_id,
                        )
                        logger.info(
                            f"Journey {journey_id} auto-transitioned to COMPLETE"
                        )
                    else:
                        # For failed/cancelled, sync terminal status so store
                        # workflow's wait_condition is satisfied and it exits.
                        await client.sync_execution_state(
                            tenant_id=tenant_id,
                            journey_id=journey_id,
                            state={"status": current_status},
                        )
                        logger.info(f"Journey {journey_id} marked as {current_status}")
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
