"""
Stream router — GET /v1/journeys/{journey_id}/stream

Read-only SSE event stream to observe journey execution progress.
"""

import asyncio
import json
import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse

from execution_service.routers.journeys import _get_journey_store
from execution_service.routers.execute import _get_execution_client
from reinvention_ai_integration_hub.utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id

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
        """Poll execution workflow events and yield as SSE."""
        seen_events = 0

        # Emit initial execution metadata
        metadata = {
            "type": "execution_metadata",
            "journey_id": journey_id,
            "executor_backend": "temporal",
            "status": state.get("status", "running"),
        }
        yield f"data: {json.dumps(metadata)}\n\n"

        try:
            while True:
                await asyncio.sleep(2)

                events = await client.query_execution_events(exec_workflow_id)
                new_events = events[seen_events:]
                for event in new_events:
                    yield f"data: {json.dumps(event)}\n\n"
                seen_events = len(events)

                status_resp = await client.query_execution_status(exec_workflow_id)
                if status_resp.get("status") in ("success", "failed"):
                    final_events = await client.query_execution_events(exec_workflow_id)
                    for event in final_events[seen_events:]:
                        yield f"data: {json.dumps(event)}\n\n"
                    break
        except Exception as poll_err:
            logger.error(
                "SSE stream error for journey %s (exec_wf=%s): %s",
                journey_id,
                exec_workflow_id,
                poll_err,
                exc_info=True,
            )
            error_event = {
                "type": "error",
                "error": f"Stream error: {poll_err}",
                "journey_id": journey_id,
            }
            yield f"data: {json.dumps(error_event)}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
