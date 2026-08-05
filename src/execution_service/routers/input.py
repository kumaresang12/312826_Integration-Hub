"""
Input router — POST /v1/journeys/{journey_id}/input

Send HITL input/approval to a running journey execution.
"""

import logging
import os
from typing import Any

import httpx
from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.models.requests import SendJourneyInputRequest
from execution_service.models.responses import SendInputResponse
from execution_service.routers.journeys import _get_journey_store
from execution_service.routers.execute import _get_execution_client
from execution_service.utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["input"])


@router.post("/{journey_id}/input", response_model=SendInputResponse)
async def send_journey_input(
    journey_id: str,
    request: SendJourneyInputRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """
    Send input/approval to a running journey execution.

    Supports resume and pause signals for HITL workflows.
    The signal is forwarded to the execution workflow as a step approval
    or HITL tool response depending on the payload content.
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Send journey input - api=POST /v1/journeys/{journey_id}/input, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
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
        _is_manual = request.payload and request.payload.get("type") == "manual"
        _scenario = (request.payload or {}).get("scenario")

        if _scenario in {"medical_medicine_approval", "medical_medicine_input"}:
            decision = (request.payload or {}).get("decision")
            if not decision:
                decision = "approved" if request.signal == "resume" else "rejected"
            resume_url = os.getenv(
                "MEDICAL_AGENT_RESUME_URL",
                "http://localhost:8010/api/medical/resume",
            )
            async with httpx.AsyncClient(timeout=30.0) as medical_client:
                response = await medical_client.post(
                    resume_url,
                    json={
                        "workflow_id": exec_workflow_id,
                        "gate_id": (request.payload or {}).get("gate_id"),
                        "decision": decision,
                        "note": request.comment or (request.payload or {}).get("note"),
                        "user_input": (request.payload or {}).get("user_message"),
                    },
                )
                response.raise_for_status()
            return SendInputResponse(
                journey_id=journey_id,
                signal=request.signal,
                step_id=request.step_id,
            )

        if request.signal == "resume":
            if _is_manual:
                # Manual resume — lift the workflow-level pause flag
                await client.send_manual_resume(workflow_id=exec_workflow_id)
            else:
                # Check if this is a tool-level HITL response or step approval.
                # Tool-level responses always carry tool_name; async_agent_polling
                # may also carry scenario without tool_name — detect both.
                _is_tool_hitl = (
                    request.payload
                    and (
                        "tool_name" in request.payload
                        or request.payload.get("scenario") in (
                            "async_agent_polling",
                            "tool_failure",
                            "list_selection",
                            "missing_input",
                            "file_upload",
                            "conversational",
                            "approval",
                        )
                    )
                )
                if _is_tool_hitl:
                    # Tool-level HITL response
                    hitl_payload: dict[str, Any] = {
                        "step_id": request.step_id,
                        **request.payload,
                    }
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
            if _is_manual:
                # Manual pause — set the workflow-level pause flag
                await client.send_manual_pause(workflow_id=exec_workflow_id)
            else:
                # HITL pause — rejection / hold signal on a specific step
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
