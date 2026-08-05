"""Chat completion endpoints (streaming and non-streaming)."""

import logging
import re
import time
from collections import OrderedDict
from collections.abc import AsyncIterator

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from models.chat_completion import ChatCompletionRequest, ChatCompletionResponse
from services.journey_builder_service import JourneyBuilderService
from services.redis_llm_cache_service import get_llm_cache_service
from utils.locale import resolve_locale, t
from utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/chat", tags=["chat"])

# Shared service instance — initialised once at import time
_journey_builder_service = JourneyBuilderService()
_llm_cache_service = get_llm_cache_service()
_semantic_first_prompt_seen: OrderedDict[str, None] = OrderedDict()
_semantic_first_prompt_seen_max = 10000
_WORKFLOW_ID_RE = re.compile(
    r"(?:[\"']?\bworkflow_id\b[\"']?\s*[:=]\s*`?[\"']?)"
    r"(?P<workflow_id>WF_\d{6}_\d{2})",
    re.I,
)


def _extract_workflow_id(payload: str) -> str | None:
    match = _WORKFLOW_ID_RE.search(payload or "")
    if match is None:
        return None
    return match.group("workflow_id")


def _refresh_cached_payload_workflow_id(
    payload: str,
    new_workflow_id: str | None,
) -> tuple[str, str | None, str | None]:
    cached_workflow_id = _extract_workflow_id(payload)
    if not cached_workflow_id or not new_workflow_id:
        return payload, None, None

    return (
        payload.replace(cached_workflow_id, new_workflow_id),
        cached_workflow_id,
        new_workflow_id,
    )


def _refresh_cached_completion_workflow_id(
    response: ChatCompletionResponse,
    new_workflow_id: str | None,
) -> tuple[ChatCompletionResponse, str | None, str | None]:
    payload = response.model_dump_json()
    refreshed_payload, cached_workflow_id, new_workflow_id = (
        _refresh_cached_payload_workflow_id(payload, new_workflow_id)
    )
    if not new_workflow_id:
        return response, cached_workflow_id, None
    return (
        ChatCompletionResponse.model_validate_json(refreshed_payload),
        cached_workflow_id,
        new_workflow_id,
    )


def _ms_since(start: float) -> str:
    return f"{((time.perf_counter() - start) * 1000):.2f}"


def _semantic_cache_gate(
    tenant_id: str,
    request: ChatCompletionRequest,
) -> tuple[bool, str]:
    """Allow semantic cache for first prompt sessions, except ask mode."""
    if getattr(request, "ask_mode", False):
        return False, "semantic-ask-mode-only"

    if getattr(request, "workflow_journey_id", None) or getattr(request, "workflow_id", None):
        return False, "semantic-first-prompt-only"

    roles = [str(getattr(msg, "role", "")).strip().lower() for msg in request.messages]
    if not any(role == "user" for role in roles):
        return False, "semantic-first-prompt-only"
    if any(role in {"assistant", "tool"} for role in roles):
        return False, "semantic-first-prompt-only"

    session_id = (getattr(request, "conversation_id", None) or getattr(request, "chat_id", None) or "").strip()
    if not session_id:
        # Fallback: without stable IDs, treat user-only requests as first prompts.
        return True, "semantic"

    key = f"{tenant_id}:{session_id}"
    if key in _semantic_first_prompt_seen:
        return False, "semantic-first-prompt-only"

    _semantic_first_prompt_seen[key] = None
    _semantic_first_prompt_seen.move_to_end(key)
    while len(_semantic_first_prompt_seen) > _semantic_first_prompt_seen_max:
        _semantic_first_prompt_seen.popitem(last=False)
    return True, "semantic"


async def _yield_cached_sse(payload: str) -> AsyncIterator[str]:
    if payload:
        yield payload


async def _capture_stream_and_cache(
    stream: AsyncIterator[str],
    tenant_id: str,
    cache_request: ChatCompletionRequest,
) -> AsyncIterator[str]:
    chunks: list[str] = []
    async for chunk in stream:
        chunks.append(chunk)
        yield chunk

    if chunks:
        payload = "".join(chunks)
        miss_workflow_id = _extract_workflow_id(payload)
        logger.info(
            "[LLM_CACHE][workflow_id][stream] cache_miss tenant=%s workflow_id=%s",
            tenant_id,
            miss_workflow_id,
        )
        if hasattr(_llm_cache_service, "store_semantic_stream"):
            try:
                _ = await _llm_cache_service.store_semantic_stream(
                    tenant_id=tenant_id,
                    request=cache_request,
                    payload=payload,
                    variant="stream",
                )
            except Exception as exc:
                logger.warning(
                    "[LLM_CACHE] store_semantic_stream failed tenant=%s error=%s",
                    tenant_id,
                    exc,
                )


@router.post("/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    request: ChatCompletionRequest,
    response: Response,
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
    x_locale: str | None = Header(
        None, alias="x-locale", description="Preferred language (e.g. 'ja')"
    ),
    accept_language: str | None = Header(
        None, alias="Accept-Language", description="Browser-style language preference"
    ),
):
    """Create chat completion with MCP backend."""
    request_started = time.perf_counter()
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)
    # Resolve effective locale (body > x-locale > Accept-Language > 'en') and
    # normalize it onto the request so it flows to the cache key and services.
    request.locale = resolve_locale(request.locale, x_locale, accept_language)

    try:
        logger.info(
            f"Chat completion request - api=POST /v1/chat/completions, tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}, "
            f"trace_id: {trace_id}"
        )
        cache_request = request.model_copy(deep=True)
        semantic_cache_allowed, semantic_skip_reason = _semantic_cache_gate(
            tenant_id,
            cache_request,
        )

        if semantic_cache_allowed:
            if hasattr(_llm_cache_service, "get_semantic_completion"):
                try:
                    semantic_response, semantic_score = (
                        await _llm_cache_service.get_semantic_completion(
                            tenant_id=tenant_id,
                            request=cache_request,
                            variant="completion",
                        )
                    )
                    if semantic_response is not None:
                        cached_payload = semantic_response.model_dump_json()
                        service_workflow_id = (
                            await _journey_builder_service.create_cached_hit_workflow_id(
                                tenant_id=tenant_id,
                                cached_payload=cached_payload,
                                previous_workflow_id=_extract_workflow_id(
                                    cached_payload
                                ),
                                subject_token=token_claims.token_str,
                            )
                        )
                        semantic_response, cached_workflow_id, refreshed_workflow_id = (
                            _refresh_cached_completion_workflow_id(
                                semantic_response,
                                service_workflow_id,
                            )
                        )
                        logger.info(
                            "[LLM_CACHE][workflow_id][completion] cache_hit tenant=%s previous_workflow_id=%s new_workflow_id=%s",
                            tenant_id,
                            cached_workflow_id,
                            refreshed_workflow_id,
                        )
                        response.headers["X-Cache"] = "HIT"
                        response.headers["X-Cache-Match"] = "semantic"
                        response.headers["X-Cache-Similarity"] = f"{semantic_score:.4f}"
                        response.headers["X-Cache-Hit-Time-Ms"] = _ms_since(
                            request_started
                        )
                        if refreshed_workflow_id:
                            response.headers["X-Cache-Workflow-Id"] = refreshed_workflow_id
                        return semantic_response
                except Exception as exc:
                    logger.warning(
                        "[LLM_CACHE] get_semantic_completion failed tenant=%s error=%s",
                        tenant_id,
                        exc,
                    )

        completion_response = await _journey_builder_service.chat_completion(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            subject_token=token_claims.token_str,
            trace_id=trace_id,
        )
        if semantic_cache_allowed:
            miss_workflow_id = _extract_workflow_id(completion_response.model_dump_json())
            logger.info(
                "[LLM_CACHE][workflow_id][completion] cache_miss tenant=%s workflow_id=%s",
                tenant_id,
                miss_workflow_id,
            )

        if semantic_cache_allowed and hasattr(_llm_cache_service, "store_semantic_completion"):
            try:
                _ = await _llm_cache_service.store_semantic_completion(
                    tenant_id=tenant_id,
                    request=cache_request,
                    response=completion_response,
                    variant="completion",
                )
            except Exception as exc:
                logger.warning(
                    "[LLM_CACHE] store_semantic_completion failed tenant=%s error=%s",
                    tenant_id,
                    exc,
                )
        if semantic_cache_allowed:
            response.headers["X-Cache"] = "MISS"
            response.headers["X-Cache-Match"] = "semantic"
            response.headers["X-Cache-Similarity"] = "0.0000"
            response.headers["X-Cache-Miss-Time-Ms"] = _ms_since(request_started)
        else:
            response.headers["X-Cache"] = "SKIP"
            response.headers["X-Cache-Match"] = semantic_skip_reason
            response.headers["X-Cache-Similarity"] = "0.0000"
            response.headers["X-Cache-Skip-Time-Ms"] = _ms_since(request_started)

        return completion_response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat completion: {e!s}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=t("error.internal", getattr(request, "locale", "en")),
        )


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
    x_locale: str | None = Header(
        None, alias="x-locale", description="Preferred language (e.g. 'ja')"
    ),
    accept_language: str | None = Header(
        None, alias="Accept-Language", description="Browser-style language preference"
    ),
):
    """Create streaming chat completion with MCP backend (Server-Sent Events)."""
    request_started = time.perf_counter()
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)
    # Resolve effective locale (body > x-locale > Accept-Language > 'en') and
    # normalize it onto the request so it flows to the cache key and services.
    request.locale = resolve_locale(request.locale, x_locale, accept_language)

    try:
        logger.info(
            f"Streaming chat request - api=POST /v1/chat/completions/stream, tenant: {tenant_id}, "
            f"product: {x_product_caller}, txn: {x_transaction_id}, "
            f"trace_id: {trace_id}"
        )
        cache_request = request.model_copy(deep=True)
        semantic_cache_allowed, semantic_skip_reason = _semantic_cache_gate(
            tenant_id,
            cache_request,
        )

        if semantic_cache_allowed:
            if hasattr(_llm_cache_service, "get_semantic_stream"):
                try:
                    semantic_sse, semantic_score = await _llm_cache_service.get_semantic_stream(
                        tenant_id=tenant_id,
                        request=cache_request,
                        variant="stream",
                    )
                    if semantic_sse is not None:
                        service_workflow_id = (
                            await _journey_builder_service.create_cached_hit_workflow_id(
                                tenant_id=tenant_id,
                                cached_payload=semantic_sse,
                                previous_workflow_id=_extract_workflow_id(
                                    semantic_sse
                                ),
                                subject_token=token_claims.token_str,
                            )
                        )
                        semantic_sse, cached_workflow_id, refreshed_workflow_id = (
                            _refresh_cached_payload_workflow_id(
                                semantic_sse,
                                service_workflow_id,
                            )
                        )
                        logger.info(
                            "[LLM_CACHE][workflow_id][stream] cache_hit tenant=%s previous_workflow_id=%s new_workflow_id=%s",
                            tenant_id,
                            cached_workflow_id,
                            refreshed_workflow_id,
                        )
                        headers = {
                            "Cache-Control": "no-cache",
                            "Connection": "keep-alive",
                            "X-Accel-Buffering": "no",
                            "X-Cache": "HIT",
                            "X-Cache-Match": "semantic",
                            "X-Cache-Similarity": f"{semantic_score:.4f}",
                            "X-Cache-Hit-Time-Ms": _ms_since(request_started),
                        }
                        if refreshed_workflow_id:
                            headers["X-Cache-Workflow-Id"] = refreshed_workflow_id
                        return StreamingResponse(
                            _yield_cached_sse(semantic_sse),
                            media_type="text/event-stream",
                            headers=headers,
                        )
                except Exception as exc:
                    logger.warning(
                        "[LLM_CACHE] get_semantic_stream failed tenant=%s error=%s",
                        tenant_id,
                        exc,
                    )

        request.stream = True

        source_stream = _journey_builder_service.chat_completion_stream(
            tenant_id=tenant_id,
            request=request,
            transaction_id=x_transaction_id,
            product_caller=x_product_caller,
            subject_token=token_claims.token_str,
            trace_id=trace_id,
        )
        stream: AsyncIterator[str] = source_stream
        if semantic_cache_allowed:
            stream = _capture_stream_and_cache(
                source_stream,
                tenant_id,
                cache_request,
            )

        stream_headers = {
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "X-Cache": "MISS",
            "X-Cache-Similarity": "0.0000",
        }
        if semantic_cache_allowed:
            stream_headers["X-Cache-Match"] = "semantic"
            stream_headers["X-Cache-Miss-Time-Ms"] = _ms_since(request_started)
        else:
            stream_headers["X-Cache"] = "SKIP"
            stream_headers["X-Cache-Match"] = semantic_skip_reason
            stream_headers["X-Cache-Skip-Time-Ms"] = _ms_since(request_started)

        return StreamingResponse(
            stream,
            media_type="text/event-stream",
            headers=stream_headers,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in streaming chat: {e!s}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again later.")


@router.get("/journeys/{journey_id}/reconnect/stream")
async def reconnect_journey_stream(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId"),
    trace_id: str | None = Header(None, alias="trace-id"),
    x_locale: str | None = Header(
        None, alias="x-locale", description="Preferred language (e.g. 'ja')"
    ),
    accept_language: str | None = Header(
        None, alias="Accept-Language", description="Browser-style language preference"
    ),
):
    """Reconnect to an executing or completed journey and replay execution events + PPT flow."""
    validate_product_caller(x_product_caller)
    validate_transaction_id(x_transaction_id)
    validate_trace_id(trace_id)
    locale = resolve_locale(None, x_locale, accept_language)

    stream = _journey_builder_service.reconnect_workflow_stream(
        workflow_id=journey_id,
        tenant_id=tenant_id,
        transaction_id=x_transaction_id,
        product_caller=x_product_caller,
        subject_token=token_claims.token_str,
        locale=locale,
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


@router.post("/cache/invalidate")
async def invalidate_chat_cache(
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id", description="Tenant ID"),
    cache_key: str | None = Query(
        None,
        description="Optional exact cache key. When omitted, clears all tenant cache entries.",
    ),
):
    """Invalidate Redis cache entries for chat completions."""
    _ = token_claims

    if cache_key:
        deleted = await _llm_cache_service.invalidate_key(cache_key)
        return {"scope": "key", "cache_key": cache_key, "deleted": deleted}

    deleted = await _llm_cache_service.invalidate_tenant(tenant_id)
    return {"scope": "tenant", "tenant_id": tenant_id, "deleted": deleted}
