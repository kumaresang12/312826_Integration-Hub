"""Chat completion endpoints (streaming and non-streaming)."""

import json
import logging
import time
import uuid

from auth import TokenClaims, get_token_claims
from auth.client_scope import get_allowed_service_lines
from fastapi import APIRouter, Depends, Header, HTTPException
from services.scope_classifier import classify_message_scope
from fastapi.responses import StreamingResponse
from models.chat_completion import (
    ChatCompletionChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionUsage,
    ChatMessage,
)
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
    # TEMPORARY: client scope headers — remove when EM has client tagging
    x_client_id: str | None = Header(
        None, alias="X-Client-ID", description="Client identifier (e.g. GSK, NOVARTIS)"
    ),
    x_service_line_override: str | None = Header(
        None, alias="X-Service-Line-Override", description="Bypass Haiku classifier — for curl testing"
    ),
):
    """Create chat completion with MCP backend."""
    try:
        logger.info(
            f"Chat completion request - tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}"
        )

        # --- TEMPORARY: client scope gate (remove when EM has client tagging) ---
        if x_client_id:
            allowed = get_allowed_service_lines(token_claims.user_id, x_client_id)
            if allowed is None:
                raise HTTPException(
                    status_code=403,
                    detail=f"Client '{x_client_id}' is not assigned to your account.",
                )
            if x_service_line_override:
                detected_bucket = x_service_line_override
            else:
                user_message = next(
                    (m.content for m in reversed(request.messages) if m.role == "user"),
                    "",
                )
                detected_bucket = await classify_message_scope(user_message)
            if detected_bucket not in allowed:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"This question falls under '{detected_bucket}', which is not in scope "
                        f"for your {x_client_id} engagement. "
                        f"Allowed service lines: {', '.join(allowed)}."
                    ),
                )
            logger.info("Scope check passed — client: %s, bucket: %s", x_client_id, detected_bucket)
        # --- END TEMPORARY ---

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
    # TEMPORARY: client scope headers — remove when EM has client tagging
    x_client_id: str | None = Header(
        None, alias="X-Client-ID", description="Client identifier (e.g. GSK, NOVARTIS)"
    ),
    x_service_line_override: str | None = Header(
        None, alias="X-Service-Line-Override", description="Bypass Haiku classifier — for curl testing"
    ),
):
    """Create streaming chat completion with MCP backend (Server-Sent Events)."""
    try:
        logger.info(
            f"Streaming chat request - tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}"
        )

        # --- TEMPORARY: client scope gate (remove when EM has client tagging) ---
        if x_client_id:
            allowed = get_allowed_service_lines(token_claims.user_id, x_client_id)
            if allowed is None:
                raise HTTPException(
                    status_code=403,
                    detail=f"Client '{x_client_id}' is not assigned to your account.",
                )
            if x_service_line_override:
                detected_bucket = x_service_line_override
            else:
                user_message = next(
                    (m.content for m in reversed(request.messages) if m.role == "user"),
                    "",
                )
                detected_bucket = await classify_message_scope(user_message)
            if detected_bucket not in allowed:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"This question falls under '{detected_bucket}', which is not in scope "
                        f"for your {x_client_id} engagement. "
                        f"Allowed service lines: {', '.join(allowed)}."
                    ),
                )
            logger.info("Scope check passed — client: %s, bucket: %s", x_client_id, detected_bucket)
        # --- END TEMPORARY ---

        request.stream = True

        stream = _journey_builder_service.chat_completion_stream(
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
        logger.error(f"Error in streaming chat: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {e!s}")
