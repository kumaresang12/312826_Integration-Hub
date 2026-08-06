"""
Stream router — GET /v1/journeys/{journey_id}/stream

Read-only SSE event stream to observe journey execution progress.
"""

import asyncio
import json
import logging

from Common_Utility.reinvention_ai_auth_shim import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse

from execution_service.routers.journeys import _get_journey_store
from execution_service.routers.execute import _get_execution_client
from execution_service.executor.models import StepEvent
from execution_service.executor.event_formatter import format_step_event_as_sse
from execution_service.utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["stream"])


@router.get("/{journey_id}/stream")
async def stream_journey_events(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """
    Connect to a real-time journey event stream (read-only observer).

    This endpoint does NOT start execution — it attaches to an already-running
    execution workflow and streams its events.
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Stream journey events - api=GET /v1/journeys/{journey_id}/stream, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    client = _get_execution_client()

    # Get journey state to find linked execution workflow
    try:
        state = await store.get_journey_state(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    exec_workflow_id = state.get("execution_workflow_id")
    if not exec_workflow_id:
        raise HTTPException(
            status_code=409,
            detail=f"Journey {journey_id} has no active execution. Call execute/stream first.",
        )

    async def event_stream():
        """Poll execution workflow events and yield as canonical SSE."""
        seen_events = 0

        # Emit bootstrap event matching POST /execute/stream structure
        bootstrap_event = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_started",
            "eventMessage": "Journey Run Started",
            "data": {
                "journey_id": journey_id,
                "workflow_id": exec_workflow_id,
                "tenant_id": tenant_id,
            },
        }
        yield f"data: {json.dumps(bootstrap_event)}\n\n"

        terminal_states = {"success", "failed", "cancelled"}
        try:
            while True:
                await asyncio.sleep(2)

                events = await client.query_execution_events(exec_workflow_id)
                new_events = events[seen_events:]
                if new_events:
                    for event in new_events:
                        event_name = event.get("type", "unknown")
                        event_status = event.get("eventStatus") or event.get("status", "")
                        step_obj = event.get("step") or {}
                        step_id = step_obj.get("step_id") or step_obj.get("step_number") or event.get("step_id", "")
                        logger.info(
                            "[GET][SSE-EMIT] journey=%s step=%s | event=%s status=%s | seq=%d",
                            journey_id, step_id, event_name, event_status, seen_events + 1,
                        )
                        yield _format_event(event, tenant_id)
                    seen_events = len(events)
                else:
                    # SSE comment — invisible to browsers/Canvas, but sends bytes
                    # through nginx so the proxy never treats this as an idle
                    # connection and resets it mid-journey.
                    yield ": keepalive\n\n"

                status_resp = await client.query_execution_status(exec_workflow_id)
                current_status = status_resp.get("status", "running")
                logger.debug(
                    "[GET][SSE-POLL] journey=%s | wf_status=%s events_seen=%d",
                    journey_id, current_status, seen_events,
                )

                if current_status in terminal_states:
                    logger.info(
                        "[GET][SSE-TERMINAL] journey=%s | status=%s | completed=%s failed=%s skipped=%s | closing stream",
                        journey_id, current_status,
                        status_resp.get("steps_completed"), status_resp.get("steps_failed"), status_resp.get("steps_skipped"),
                    )
                    final_events = await client.query_execution_events(exec_workflow_id)
                    for event in final_events[seen_events:]:
                        yield _format_event(event, tenant_id)
                    break
        except asyncio.CancelledError:
            logger.warning(
                "[GET][SSE-CANCELLED] journey=%s | stream cancelled by client/proxy | events_seen=%d",
                journey_id, seen_events,
            )
            raise  # Must re-raise so asyncio can clean up the task
        except Exception as poll_err:
            logger.error(
                "[GET][SSE-ERROR] journey=%s exec_wf=%s | error=%s",
                journey_id, exec_workflow_id, poll_err,
                exc_info=True,
            )
            error_event = {
                "type": "error",
                "error": "An internal error occurred while streaming events.",
                "journey_id": journey_id,
            }
            yield f"data: {json.dumps(error_event)}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "X-Accel-Buffering": "no",  # Tells nginx to flush SSE bytes immediately
        },
    )


def _format_event(event: dict, tenant_id: str) -> str:
    """
    Format a workflow event dict as a canonical SSE event string.

    Reconstructs a StepEvent from the serialized dict and passes it through
    the shared event_formatter for byte-identical output to the POST endpoint.
    Falls back to raw JSON for events that cannot be deserialized.
    """
    try:
        step_event = StepEvent.model_validate(event)
        return format_step_event_as_sse(step_event, tenant_id)
    except Exception:
        safe = {k: v for k, v in event.items() if k != "event_index"}
        return f"data: {json.dumps(safe)}\n\n"
