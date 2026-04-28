"""Chat completion endpoints (streaming and non-streaming)."""

import json
import logging
import time
import uuid

from auth import TokenClaims, get_token_claims
from auth.client_scope import get_allowed_context_sources, get_clients_for_user
from fastapi import APIRouter, Depends, Header, HTTPException
from services.scope_classifier import classify_message_scope, GENERAL_BUCKET, OUT_OF_DOMAIN_BUCKET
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
            allowed = get_allowed_context_sources(token_claims.user_id, x_client_id)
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
            if detected_bucket != GENERAL_BUCKET and detected_bucket != OUT_OF_DOMAIN_BUCKET and detected_bucket not in allowed:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"This question requires '{detected_bucket}', which is not available "
                        f"for your {x_client_id} engagement. "
                        f"Available context sources: {', '.join(allowed)}."
                    ),
                )
            logger.info("Scope check passed — client: %s, bucket: %s", x_client_id, detected_bucket)
            # TEMPORARY: build full client context and inject as leading system message.
            # inject_passthrough_prompt (journey) and ask_mode.md injection (ask) both
            # handle this correctly — see journey_builder_service.py comments.
            # Remove when real BFF layer handles tenant context injection.
            consultant_name = token_claims.raw.get("name") or token_claims.raw.get("given_name") or "Consultant"
            first_name = consultant_name.split()[0] if consultant_name else "Consultant"
            client_name = next(
                (c["client_name"] for c in get_clients_for_user(token_claims.user_id)
                 if c["client_id"].upper() == x_client_id.upper()),
                x_client_id,
            )
            client_context = (
                f"You are assisting {consultant_name}, an Accenture consultant, "
                f"on the {client_name} ({x_client_id}) engagement.\n"
                f"Always address this consultant by their first name: {first_name}.\n"
                f"Confine all context, examples, recommendations, and knowledge retrieval "
                f"to this client engagement.\n"
                f"Available context sources for this engagement: {', '.join(allowed)}."
            )
            request.client_context = client_context
            request.messages.insert(0, ChatMessage(role="system", content=client_context))
            logger.info(
                "[CLIENT_CONTEXT] Injected for %s / %s — %d chars",
                consultant_name, x_client_id, len(client_context),
            )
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
            allowed = get_allowed_context_sources(token_claims.user_id, x_client_id)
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
            if detected_bucket != GENERAL_BUCKET and detected_bucket != OUT_OF_DOMAIN_BUCKET and detected_bucket not in allowed:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"This question requires '{detected_bucket}', which is not available "
                        f"for your {x_client_id} engagement. "
                        f"Available context sources: {', '.join(allowed)}."
                    ),
                )
            logger.info("Scope check passed — client: %s, bucket: %s", x_client_id, detected_bucket)
            # TEMPORARY: build full client context and inject as leading system message.
            # For ask mode: ask_mode.md injection strips system messages and then
            # appends client_context back — see journey_builder_service.py.
            # Remove when real BFF layer handles tenant context injection.
            consultant_name = token_claims.raw.get("name") or token_claims.raw.get("given_name") or "Consultant"
            first_name = consultant_name.split()[0] if consultant_name else "Consultant"
            client_name = next(
                (c["client_name"] for c in get_clients_for_user(token_claims.user_id)
                 if c["client_id"].upper() == x_client_id.upper()),
                x_client_id,
            )
            client_context = (
                f"You are assisting {consultant_name}, an Accenture consultant, "
                f"on the {client_name} ({x_client_id}) engagement.\n"
                f"Always address this consultant by their first name: {first_name}.\n"
                f"Confine all context, examples, recommendations, and knowledge retrieval "
                f"to this client engagement.\n"
                f"Available context sources for this engagement: {', '.join(allowed)}."
            )
            request.client_context = client_context
            request.messages.insert(0, ChatMessage(role="system", content=client_context))
            logger.info(
                "[CLIENT_CONTEXT] Injected for %s / %s — %d chars",
                consultant_name, x_client_id, len(client_context),
            )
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
