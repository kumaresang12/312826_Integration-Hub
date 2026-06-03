"""Chat completion endpoints (streaming and non-streaming)."""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from models.chat_completion import ChatCompletionRequest, ChatCompletionResponse
from services.journey_builder_service import JourneyBuilderService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/chat", tags=["chat"])

# Shared service instance — initialised once at import time
_journey_builder_service = JourneyBuilderService()


@router.post("/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    request: ChatCompletionRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    x_product_caller: str | None = Header(
        None, alias="x-productCaller", description="Product caller identifier"
    ),
    x_transaction_id: str | None = Header(
        None, alias="x-transactionId", description="Transaction ID"
    ),
    trace_id: str | None = Header(
        None, alias="trace-id", description="Trace ID for distributed tracing"
    ),
):
    """Create chat completion with MCP backend."""
    try:
        _last_user_msg = ""
        if request.messages:
            for _m in reversed(request.messages):
                if _m.role == "user" and _m.content:
                    _last_user_msg = (_m.content if isinstance(_m.content, str) else str(_m.content))[:200]
                    break
        logger.info(
            f"Chat completion request - api=POST /v1/chat/completions, tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}, "
            f"trace_id: {trace_id}, "
            f"user_message: {_last_user_msg!r}"
        )

        response = await _journey_builder_service.chat_completion(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            subject_token=token_claims.token_str,
            trace_id=trace_id,
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat completion: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again later.")


@router.post("/completions/stream")
async def chat_completions_stream(
    request: ChatCompletionRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    x_product_caller: str | None = Header(
        None, alias="x-productCaller", description="Product caller identifier"
    ),
    x_transaction_id: str | None = Header(
        None, alias="x-transactionId", description="Transaction ID"
    ),
    trace_id: str | None = Header(
        None, alias="trace-id", description="Trace ID for distributed tracing"
    ),
):
    """Create streaming chat completion with MCP backend (Server-Sent Events)."""
    try:
        _last_user_msg = ""
        if request.messages:
            for _m in reversed(request.messages):
                if _m.role == "user" and _m.content:
                    _last_user_msg = (_m.content if isinstance(_m.content, str) else str(_m.content))[:200]
                    break
        logger.info(
            f"Streaming chat request - api=POST /v1/chat/completions/stream, tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}, "
            f"trace_id: {trace_id}, "
            f"user_message: {_last_user_msg!r}"
        )

        request.stream = True

        stream = _journey_builder_service.chat_completion_stream(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            subject_token=token_claims.token_str,
            trace_id=trace_id,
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
        logger.error(f"Error in streaming chat: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again later.")
