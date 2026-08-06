"""
Journey CRUD routers - Create, Get State, Get Payload, Update, Cancel, Clone.

Maps to Bruno collection endpoints:
- POST   /v1/journeys
- GET    /v1/journeys/{journey_id}
- GET    /v1/journeys/{journey_id}/payload
- PATCH  /v1/journeys/{journey_id}
- DELETE /v1/journeys/{journey_id}
- POST   /v1/journeys/{journey_id}/clone
"""

import logging
from typing import Any

from Common_Utility.reinvention_ai_auth_shim import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.models.requests import CreateJourneyRequest, UpdateJourneyRequest
from execution_service.models.responses import (
    CancelJourneyResponse,
    CloneJourneyResponse,
    CreateJourneyResponse,
    JourneyPayloadResponse,
    JourneyStateResponse,
    UpdateJourneyResponse,
)
from execution_service.services.journey_store import JourneyStoreService
from execution_service.utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["journeys"])


def _get_journey_store() -> JourneyStoreService:
    """Retrieve the singleton JourneyStoreService.

    Set during app startup via ``set_journey_store_service()``.
    """
    if _journey_store_service is None:
        raise HTTPException(
            status_code=503,
            detail="Execution service not initialised. Temporal may be unavailable.",
        )
    return _journey_store_service


# Module-level singleton — set by app.py on startup
_journey_store_service: JourneyStoreService | None = None


def set_journey_store_service(svc: JourneyStoreService) -> None:
    global _journey_store_service
    _journey_store_service = svc


# ── POST /v1/journeys ────────────────────────────────────────────────


@router.post("", response_model=CreateJourneyResponse, status_code=201)
async def create_journey(
    request: CreateJourneyRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """Create a new journey execution and store the payload in Temporal."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Create journey - api=POST /v1/journeys, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    try:
        # Store phases format directly (may be empty for initial creation).
        # Journey-level metadata travels alongside phases inside the same
        # opaque payload dict so it is persisted by the store with no
        # schema change and surfaces verbatim on later GET payload calls.
        payload: dict[str, Any] = {"phases": request.phases or []}
        if request.metadata:
            payload["metadata"] = request.metadata

        result = await store.create_journey(
            tenant_id=tenant_id,
            payload=payload,
        )
        return CreateJourneyResponse(journey_id=result["journey_id"])
    except Exception as e:
        logger.error(f"Failed to create journey: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create journey: {e!s}")


# ── GET /v1/journeys/{journey_id} ────────────────────────────────────


@router.get("/{journey_id}", response_model=JourneyStateResponse)
async def get_journey_state(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """Get current journey execution state."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Get journey state - api=GET /v1/journeys/{journey_id}, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    try:
        state = await store.get_journey_state(
            tenant_id=tenant_id, journey_id=journey_id
        )
        return JourneyStateResponse(**state)
    except Exception as e:
        logger.warning(f"Journey not found: {journey_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")


# ── GET /v1/journeys/{journey_id}/payload ─────────────────────────────


@router.get("/{journey_id}/payload", response_model=JourneyPayloadResponse)
async def get_journey_payload(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """Retrieve the workflow payload persisted via Create Journey or Update Journey."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Get journey payload - api=GET /v1/journeys/{journey_id}/payload, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    try:
        data = await store.get_journey_payload(
            tenant_id=tenant_id, journey_id=journey_id
        )
        return JourneyPayloadResponse(**data)
    except Exception as e:
        logger.warning(f"Journey not found: {journey_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")


# ── PATCH /v1/journeys/{journey_id} ──────────────────────────────────


@router.patch("/{journey_id}", response_model=UpdateJourneyResponse)
async def update_journey(
    journey_id: str,
    request: UpdateJourneyRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """Update an existing journey workflow with a new payload."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Update journey - api=PATCH /v1/journeys/{journey_id}, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()

    # Check journey state — block updates on COMPLETE or running journeys
    try:
        state = await store.get_journey_state(tenant_id, journey_id)
        current_status = state.get("status", "")
        if current_status == "COMPLETE":
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is fully completed. No updates allowed.",
            )
        if current_status == "running":
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is currently running. Cannot update.",
            )
    except HTTPException:
        raise
    except Exception:
        pass  # If state query fails, let update proceed

    try:
        # Build the payload with phases + (optional) journey-level metadata.
        # When ``metadata`` is empty we deliberately omit the key to avoid
        # clobbering a previously-stored metadata block on a phases-only
        # update (the merge-on-key behaviour of the store keeps prior keys
        # intact for any field we don't supply).
        payload: dict[str, Any] = {"phases": request.phases}
        if request.metadata:
            payload["metadata"] = request.metadata
        await store.update_journey(
            tenant_id=tenant_id,
            journey_id=journey_id,
            payload=payload,
        )
        return UpdateJourneyResponse(journey_id=journey_id)
    except Exception as e:
        logger.warning(f"Failed to update journey {journey_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")


# ── DELETE /v1/journeys/{journey_id} ──────────────────────────────────


@router.delete("/{journey_id}", response_model=CancelJourneyResponse)
async def cancel_journey(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """Gracefully cancel a running journey execution."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Cancel journey - api=DELETE /v1/journeys/{journey_id}, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    try:
        await store.cancel_journey(tenant_id=tenant_id, journey_id=journey_id)
        return CancelJourneyResponse(journey_id=journey_id)
    except Exception as e:
        logger.warning(f"Failed to cancel journey {journey_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")


# ── POST /v1/journeys/{journey_id}/clone ───────────────────────────


@router.post("/{journey_id}/clone", response_model=CloneJourneyResponse, status_code=201)
async def clone_journey(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """Deep-clone a journey workflow into a new independent workflow.

    Creates a frozen snapshot of the source journey including plan, payload,
    and completed step results. If the source is mid-execution, only
    completed steps are cloned and the new journey is set to APPROVED state.
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Clone journey - api=POST /v1/journeys/{journey_id}/clone, "
        "journey: %s, tenant: %s, "
        "trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    try:
        result = await store.clone_journey(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )
        return CloneJourneyResponse(
            source_journey_id=journey_id,
            cloned_journey_id=result["cloned_journey_id"],
            cloned_status=result["cloned_status"],
            steps_cloned=result["steps_cloned"],
        )
    except ValueError as e:
        logger.warning(f"Clone failed for journey {journey_id}: {e}")
        status_code = 409 if "cancelled" in str(e) else 404
        raise HTTPException(status_code=status_code, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to clone journey {journey_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to clone journey: {e!s}")
