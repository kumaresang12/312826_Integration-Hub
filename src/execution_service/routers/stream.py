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
from execution_service.routers.execute import (
    _drain_execution_events,
    _get_execution_client,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["stream"])


@router.get("/{journey_id}/stream")
async def stream_journey_events(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
):
    """
    Connect to a real-time journey event stream (read-only observer).

    This endpoint does NOT start execution — it attaches to an already-running
    execution workflow and streams its events.
    """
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
        last_event_index = -1

        # Emit initial execution metadata
        metadata = {
            "type": "execution_metadata",
            "journey_id": journey_id,
            "executor_backend": "temporal",
            "status": state.get("status", "running"),
        }
        yield f"data: {json.dumps(metadata)}\n\n"

        while True:
            await asyncio.sleep(2)

            events, last_event_index = await _drain_execution_events(
                client,
                exec_workflow_id,
                last_event_index,
            )
            for event in events:
                yield f"data: {json.dumps(event)}\n\n"

            status = await client.query_execution_status(exec_workflow_id)
            if status.get("status") in ("success", "failed"):
                final_events, last_event_index = await _drain_execution_events(
                    client,
                    exec_workflow_id,
                    last_event_index,
                )
                for event in final_events:
                    yield f"data: {json.dumps(event)}\n\n"
                break

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
