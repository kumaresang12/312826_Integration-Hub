"""Direct execution endpoint — streams a previously approved workflow via Temporal."""

import logging
from typing import Any

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Body, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from models.execute_request import ExecuteRequest
from services.temporal_service import get_temporal_client
# Reuse the same JourneyBuilderService singleton as the chat router so that
# _active_temporal_workflows (used for in-flight HITL routing) is shared.
from routers.chat import _journey_builder_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/execute", tags=["execute"])


@router.post("/stream")
async def execute_stream(
    request: ExecuteRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    x_product_caller: str | None = Header(
        None, alias="x-productCaller", description="Product caller identifier"
    ),
    x_transaction_id: str | None = Header(
        None, alias="x-transactionId", description="Transaction ID"
    ),
):
    """
    Stream execution of an approved workflow.

    Loads the stored execution_payload from the workflow identified by
    workflow_id and runs it through the Temporal executor, emitting the
    same SSE events as the chat-based execution path.

    Requires the workflow to be in APPROVED state.
    """
    try:
        logger.info(
            "Execute stream request — tenant: %s, workflow: %s, selection: %s, txn: %s",
            tenant_id,
            request.workflow_id,
            request.step_selection,
            x_transaction_id,
        )

        stream = _journey_builder_service.execute_workflow_stream(
            workflow_id=request.workflow_id,
            step_selection=request.step_selection,
            tenant_id=tenant_id,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
        )

        return StreamingResponse(stream, media_type="text/event-stream")

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in execute stream: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {e!s}")


@router.post("/{workflow_id}/hitl-tool-response")
async def submit_hitl_tool_response(
    workflow_id: str,
    payload: dict[str, Any] = Body(...),
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
):
    """
    Submit a human response to a tool-level HITL gate inside a running Temporal workflow.

    The payload must include:
    - ``step_id``   — ID of the paused step
    - ``tool_name`` — name of the tool that triggered the HITL gate
    - ``scenario``  — one of: list_selection | missing_input | file_upload |
                      conversational | approval | tool_failure

    Scenario-specific optional fields:
    - ``selected_value``  — for list_selection
    - ``provided_inputs`` — dict of param→value for missing_input
    - ``file_content``    — base64 file content for file_upload
    - ``file_name``       — original filename for file_upload
    - ``content_type``    — MIME type for file_upload
    - ``user_message``    — freeform text for conversational
    - ``decision``        — "approved"/"rejected"/"retry"/"skip"/"abort" for approval/tool_failure
    - ``comment``         — optional human comment for any scenario
    """
    temporal_client = get_temporal_client()
    if temporal_client is None:
        raise HTTPException(
            status_code=503,
            detail="Temporal client is not connected — executor backend may be set to local.",
        )

    required_fields = {"step_id", "tool_name", "scenario"}
    missing = required_fields - payload.keys()
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Missing required fields in payload: {', '.join(sorted(missing))}",
        )

    try:
        logger.info(
            "HITL tool response — tenant: %s, workflow: %s, step: %s, tool: %s, scenario: %s",
            tenant_id,
            workflow_id,
            payload.get("step_id"),
            payload.get("tool_name"),
            payload.get("scenario"),
        )
        await temporal_client.send_hitl_tool_response(
            workflow_id=workflow_id,
            payload=payload,
        )
        return {
            "status": "accepted",
            "message": (
                f"HITL response for tool '{payload['tool_name']}' "
                f"(scenario: {payload['scenario']}) sent to workflow {workflow_id}."
            ),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Error sending HITL tool response to workflow %s: %s", workflow_id, e, exc_info=True
        )
        raise HTTPException(status_code=500, detail=f"Failed to send HITL signal: {e!s}")
