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
):
    """Create chat completion with MCP backend."""
    try:
        logger.info(
            f"Chat completion request - tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}"
        )

        response = await _journey_builder_service.chat_completion(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            subject_token=token_claims.token_str,
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat completion: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {e!s}")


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
    x_response_format: str | None = Header(
        None,
        alias="x-response-format",
        description="Response format: 'openai' for OpenAI-compatible passthrough, default is 'content'",
    ),
):
    """Create streaming chat completion with MCP backend (Server-Sent Events)."""
    try:
        logger.info(
            f"Streaming chat request - tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}"
        )

        request.stream = True

        stream = _journey_builder_service.chat_completion_stream(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            response_format=x_response_format,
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
        logger.error(f"Error in streaming chat: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {e!s}")
