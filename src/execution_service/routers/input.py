"""
Input router — POST /v1/journeys/{journey_id}/input

Send HITL input/approval to a running journey execution.
"""

import logging
from typing import Any

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.executor.hitl_detector import HITLScenario
from execution_service.models.requests import SendJourneyInputRequest
from execution_service.models.responses import SendInputResponse
from execution_service.routers.journeys import _get_journey_store
from execution_service.routers.execute import _get_execution_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["input"])


def _extract_selected_value(selection: Any) -> Any:
    if isinstance(selection, dict):
        if "value" in selection:
            return selection["value"]
        if "selected_value" in selection:
            return selection["selected_value"]
    return selection


def _normalize_hitl_payload(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    if normalized.get("scenario") != HITLScenario.MISSING_INPUT:
        return normalized

    provided_inputs = normalized.get("provided_inputs")
    merged_inputs: dict[str, Any] = dict(provided_inputs) if isinstance(provided_inputs, dict) else {}

    for key in ("selected_suggestions", "selected_values"):
        selected = normalized.get(key)
        if isinstance(selected, dict):
            for field_name, selection in selected.items():
                merged_inputs[field_name] = _extract_selected_value(selection)

    for key in ("free_text_inputs", "user_inputs"):
        free_text = normalized.get(key)
        if isinstance(free_text, dict):
            merged_inputs.update(free_text)

    if merged_inputs:
        normalized["provided_inputs"] = merged_inputs

    return normalized


@router.post("/{journey_id}/input", response_model=SendInputResponse)
async def send_journey_input(
    journey_id: str,
    request: SendJourneyInputRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
):
    """
    Send input/approval to a running journey execution.

    Supports resume and pause signals for HITL workflows.
    The signal is forwarded to the execution workflow as a step approval
    or HITL tool response depending on the payload content.
    """
    store = _get_journey_store()
    client = _get_execution_client()

    # Get journey state to find execution workflow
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
            detail=f"Journey {journey_id} has no active execution.",
        )

    try:
        if request.signal == "resume":
            # Check if this is a tool-level HITL response or step approval
            if request.payload and "tool_name" in request.payload:
                # Tool-level HITL response
                hitl_payload: dict[str, Any] = {
                    "step_id": request.step_id,
                    **request.payload,
                }
                hitl_payload = _normalize_hitl_payload(hitl_payload)
                if request.comment:
                    hitl_payload["comment"] = request.comment
                await client.send_hitl_tool_response(
                    workflow_id=exec_workflow_id,
                    payload=hitl_payload,
                )
            else:
                # Step-level approval
                await client.send_step_approval(
                    workflow_id=exec_workflow_id,
                    step_id=request.step_id,
                    decision="approved",
                    comment=request.comment,
                )
        elif request.signal == "pause":
            # Pause is a rejection / hold signal
            await client.send_step_approval(
                workflow_id=exec_workflow_id,
                step_id=request.step_id,
                decision="rejected",
                comment=request.comment,
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown signal: {request.signal}. Use 'resume' or 'pause'.",
            )

        return SendInputResponse(
            journey_id=journey_id,
            signal=request.signal,
            step_id=request.step_id,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to send input to journey {journey_id}: {e}", exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send input: {e!s}",
        )
