"""
Step result router — GET/PUT /v1/journeys/{journey_id}/steps/{step_id}
"""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.models.requests import UpdateStepOutputRequest
from execution_service.models.responses import StepResultResponse
from execution_service.routers.journeys import _get_journey_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["steps"])


@router.get(
    "/{journey_id}/steps/{step_id}",
    response_model=StepResultResponse,
)
async def get_step_result(
    journey_id: str,
    step_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
):
    """Get result and execution details for a specific step."""
    store = _get_journey_store()
    try:
        result = await store.get_step_result(
            tenant_id=tenant_id,
            journey_id=journey_id,
            step_id=step_id,
        )
        if result is None:
            raise HTTPException(
                status_code=404,
                detail=f"Step {step_id} not found in journey {journey_id}",
            )
        return StepResultResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to get step result {journey_id}/{step_id}: {e}")
        raise HTTPException(
            status_code=404,
            detail=f"Journey not found: {journey_id}",
        )


@router.put(
    "/{journey_id}/steps/{step_id}/output",
    response_model=StepResultResponse,
)
async def update_step_output(
    journey_id: str,
    step_id: str,
    request: UpdateStepOutputRequest,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
):
    """Update a completed step's output text.

    Allows editing a step's output between manual step executions so that
    subsequent steps receive the modified content as previous_results.
    """
    store = _get_journey_store()

    # Verify the step exists before updating
    try:
        existing = await store.get_step_result(
            tenant_id=tenant_id,
            journey_id=journey_id,
            step_id=step_id,
        )
        if existing is None:
            raise HTTPException(
                status_code=404,
                detail=f"Step {step_id} not found in journey {journey_id}",
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to verify step {journey_id}/{step_id}: {e}")
        raise HTTPException(
            status_code=404,
            detail=f"Journey not found: {journey_id}",
        )

    # Update the step output in Temporal workflows
    try:
        await store.update_step_output(
            tenant_id=tenant_id,
            journey_id=journey_id,
            step_id=step_id,
            output=request.output,
        )
    except Exception as e:
        logger.error(f"Failed to update step output {journey_id}/{step_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update step output: {e}",
        )

    # Return the updated step result
    updated = await store.get_step_result(
        tenant_id=tenant_id,
        journey_id=journey_id,
        step_id=step_id,
    )
    return StepResultResponse(**updated)
