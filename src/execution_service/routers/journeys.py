"""
Journey CRUD routers — Create, Get State, Get Payload, Update, Cancel.

Maps to Bruno collection endpoints:
- POST   /v1/journeys
- GET    /v1/journeys/{journey_id}
- GET    /v1/journeys/{journey_id}/payload
- PATCH  /v1/journeys/{journey_id}
- DELETE /v1/journeys/{journey_id}
"""

import logging
from typing import Any

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.models.requests import CreateJourneyRequest, UpdateJourneyRequest
from execution_service.models.responses import (
    CancelJourneyResponse,
    CreateJourneyResponse,
    JourneyPayloadResponse,
    JourneyStateResponse,
    UpdateJourneyResponse,
)
from execution_service.services.journey_store import JourneyStoreService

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
):
    """Create a new journey execution and store the payload in Temporal."""
    store = _get_journey_store()
    try:
        # Store phases format directly (may be empty for initial creation)
        payload = {"phases": request.phases or []}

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
):
    """Get current journey execution state."""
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
):
    """Retrieve the workflow payload persisted via Create Journey or Update Journey."""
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
):
    """Update an existing journey workflow with a new payload."""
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
        await store.update_journey(
            tenant_id=tenant_id,
            journey_id=journey_id,
            payload={"phases": request.phases},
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
):
    """Gracefully cancel a running journey execution."""
    store = _get_journey_store()
    try:
        await store.cancel_journey(tenant_id=tenant_id, journey_id=journey_id)
        return CancelJourneyResponse(journey_id=journey_id)
    except Exception as e:
        logger.warning(f"Failed to cancel journey {journey_id}: {e}")
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")
