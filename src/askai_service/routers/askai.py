"""Ask AI streaming endpoint.

``POST /v1/ask-ai/stream`` — retrieves Enterprise Memory context for the user's
question and streams an LLM answer via Server-Sent Events.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Header
from fastapi.responses import StreamingResponse

from askai_service.models.askai import AskAiRequest
from askai_service.services.askai_service import AskAiService
from Common_Utility.reinvention_ai_auth_shim import TokenClaims, get_token_claims
from Common_Utility.Utils.validation import (
    validate_product_caller,
    validate_trace_id,
    validate_transaction_id,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/ask-ai", tags=["ask-ai"])

# Shared service instance — initialised once at import time.
_askai_service = AskAiService()

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


@router.post("/stream")
async def ask_ai_stream(
    request: AskAiRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id"),
    transaction_id: str | None = Header(None, alias="x-transactionId"),
    product_caller: str | None = Header(None, alias="x-productCaller"),
) -> StreamingResponse:
    """Stream an Ask AI answer as Server-Sent Events."""
    # Router-level header validation (raises HTTP 400 on malformed values).
    validate_trace_id(trace_id)
    validate_transaction_id(transaction_id)
    validate_product_caller(product_caller)

    logger.info(
        "[ASKAI] request — tenant=%s, collection=%s, conversation=%s",
        tenant_id,
        request.collection_id,
        request.conversation_id,
    )

    generator = _askai_service.stream_answer(
        request=request,
        tenant_id=tenant_id,
        subject_token=token_claims.token_str,
        trace_id=trace_id,
        transaction_id=transaction_id,
        product_caller=product_caller,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers=_SSE_HEADERS,
    )


@router.post("/cache/invalidate")
async def invalidate_query_route_cache(
    _token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
) -> dict[str, object]:
    """Flush the Ask AI query→route semantic cache only.

    This clears cached ``query → (collection_id, app_id)`` mappings so the next
    request re-resolves them from the live Enterprise Memory catalog. The shared
    LLM response cache is never touched.
    """
    removed = _askai_service.invalidate_query_route_cache()
    logger.info(
        "[ASKAI] query-route cache invalidated — tenant=%s, removed=%d",
        tenant_id,
        removed,
    )
    return {"status": "ok", "removed": removed}
