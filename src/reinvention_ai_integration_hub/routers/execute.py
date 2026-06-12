"""Direct execution endpoint — streams a previously approved workflow via Temporal."""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from models.execute_request import ExecuteRequest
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

        stream = await _journey_builder_service.execute_workflow_stream(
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
