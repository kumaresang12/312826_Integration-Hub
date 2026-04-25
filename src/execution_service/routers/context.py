"""
Workflow context router — GET /v1/journeys/{journey_id}/context

Returns the full workflow context needed for Workflow Ask Mode:
  - Current state (status, execution counts, plan, timestamps)
  - Stored payload (journey plan with phases/steps/tools)
  - All step results (output, errors, durations)

This endpoint is called by the Journey Builder's WorkflowContextSource
when the user has workflow_ask_mode=True in a chat completion request.
"""

import logging
from typing import Any

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.routers.journeys import _get_journey_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["context"])


@router.get("/{journey_id}/context")
async def get_workflow_context(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
) -> dict[str, Any]:
    """
    Return the full workflow context for Workflow Ask Mode Q&A.

    Aggregates state, payload, and step results into one response so the
    caller can build a rich LLM context without multiple round-trips.
    """
    store = _get_journey_store()

    try:
        state = await store.get_journey_state(tenant_id, journey_id)
    except Exception as e:
        logger.warning(f"[WORKFLOW_CTX] Failed to get state for {journey_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        payload_data = await store.get_journey_payload(tenant_id, journey_id)
    except Exception as e:
        logger.warning(f"[WORKFLOW_CTX] Failed to get payload for {journey_id}: {e}")
        payload_data = {}

    try:
        step_results = await store.get_all_step_results(tenant_id, journey_id)
    except Exception as e:
        logger.warning(f"[WORKFLOW_CTX] Failed to get step results for {journey_id}: {e}")
        step_results = {}

    return {
        "journey_id": journey_id,
        "status": state.get("status"),
        "plan": state.get("plan"),
        "current_step": state.get("current_step"),
        "steps_completed": state.get("steps_completed", 0),
        "steps_failed": state.get("steps_failed", 0),
        "steps_skipped": state.get("steps_skipped", 0),
        "total_steps": state.get("total_steps", 0),
        "payload": payload_data.get("payload", {}),
        "step_results": step_results,
        "created_at": state.get("created_at"),
        "updated_at": state.get("updated_at"),
    }
