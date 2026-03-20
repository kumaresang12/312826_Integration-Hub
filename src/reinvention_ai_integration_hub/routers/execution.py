"""Direct execution endpoint — phase/step play-button support."""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from models.execution_request import DirectExecutionRequest
from services.journey_builder_service import JourneyBuilderService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/executions", tags=["executions"])

# Shared service instance — same singleton as the chat router
_journey_builder_service = JourneyBuilderService()


@router.post("/stream")
async def execute_stream(
    request: DirectExecutionRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    x_product_caller: str | None = Header(
        None, alias="x-productCaller", description="Product caller identifier"
    ),
    x_transaction_id: str | None = Header(
        None, alias="x-transactionId", description="Transaction ID"
    ),
):
    """Execute a journey plan directly via phase/step selection.

    Accepts the execution_payload produced during the planning/chat phase and an
    optional step_selection (phase names or step IDs). Streams SSE execution events
    identical to POST /v1/chat/completions/stream.

    If the selected step has unsatisfied dependencies a hitl_awaiting_selection
    event is streamed back — the caller should re-POST with an adjusted
    step_selection from the options provided in that event.
    """
    try:
        logger.info(
            f"Direct execution request - tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}, "
            f"step_selection: {request.step_selection}"
        )

        stream = _journey_builder_service.direct_execute_stream(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            subject_token=token_claims.token_str,
        )

        return StreamingResponse(
            stream,
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in direct execution stream: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {e!s}")
