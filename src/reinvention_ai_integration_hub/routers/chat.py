"""Chat completion endpoints (streaming and non-streaming)."""

import json
import logging
import time
import uuid

from auth import TokenClaims, get_token_claims
from auth.scope_token import verify_scope_token
from fastapi import APIRouter, Depends, Header, HTTPException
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
    x_scope_token: str | None = Header(
        None, alias="X-Scope-Token", description="ASL-signed scope JWT (client + allowed sources)"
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

        # --- Client scope gate: verify ASL-signed scope token ---
        try:
            scope_claims = verify_scope_token(x_scope_token)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        if scope_claims:
            allowed = scope_claims["allowed_context_sources"]
            client_id = scope_claims["client_id"]
            client_name = scope_claims["client_name"]
            request.allowed_context_sources = allowed
            logger.info("[CLIENT_SCOPE] Client: %s — allowed sources: %s", client_id, allowed)
            consultant_name = token_claims.raw.get("name") or token_claims.raw.get("given_name") or "Consultant"
            first_name = consultant_name.split()[0] if consultant_name else "Consultant"
            client_context = (
                f"You are assisting {consultant_name}, an Accenture consultant, "
                f"on the {client_name} ({client_id}) engagement.\n"
                f"Always address this consultant by their first name: {first_name}.\n"
                f"Confine all context, examples, recommendations, and knowledge retrieval "
                f"to this client engagement.\n"
                f"Available context sources for this engagement: {', '.join(allowed)}."
            )
            request.client_context = client_context
            request.messages.insert(0, ChatMessage(role="system", content=client_context))
            logger.info(
                "[CLIENT_CONTEXT] Injected for %s / %s — %d chars",
                consultant_name, client_id, len(client_context),
            )
        # --- End client scope gate ---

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
    x_scope_token: str | None = Header(
        None, alias="X-Scope-Token", description="ASL-signed scope JWT (client + allowed sources)"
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

        # --- Client scope gate: verify ASL-signed scope token ---
        try:
            scope_claims = verify_scope_token(x_scope_token)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        if scope_claims:
            allowed = scope_claims["allowed_context_sources"]
            client_id = scope_claims["client_id"]
            client_name = scope_claims["client_name"]
            request.allowed_context_sources = allowed
            logger.info("[CLIENT_SCOPE] Client: %s — allowed sources: %s", client_id, allowed)
            consultant_name = token_claims.raw.get("name") or token_claims.raw.get("given_name") or "Consultant"
            first_name = consultant_name.split()[0] if consultant_name else "Consultant"
            client_context = (
                f"You are assisting {consultant_name}, an Accenture consultant, "
                f"on the {client_name} ({client_id}) engagement.\n"
                f"Always address this consultant by their first name: {first_name}.\n"
                f"Confine all context, examples, recommendations, and knowledge retrieval "
                f"to this client engagement.\n"
                f"Available context sources for this engagement: {', '.join(allowed)}."
            )
            request.client_context = client_context
            request.messages.insert(0, ChatMessage(role="system", content=client_context))
            logger.info(
                "[CLIENT_CONTEXT] Injected for %s / %s — %d chars",
                consultant_name, client_id, len(client_context),
            )
        # --- End client scope gate ---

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
