"""
Planning router — /v1/journeys/{journey_id}/plan/*

Manages planning state transitions for a journey.
Called by JB service during the conversational planning flow.

Routes:
  POST /v1/journeys/{journey_id}/plan/attach          — attach plan + payload → PLAN_READY
  POST /v1/journeys/{journey_id}/plan/approve         — PLAN_READY → APPROVED
  POST /v1/journeys/{journey_id}/plan/reject          — PLAN_READY → THINKING
  POST /v1/journeys/{journey_id}/plan/replan          — PLAN_READY → THINKING (with notes)
  POST /v1/journeys/{journey_id}/plan/thinking-state  — update clarification metadata
  POST /v1/journeys/{journey_id}/plan/complete        — mark planning COMPLETE post-execution
"""

import logging
from typing import Any

from Common_Utility.reinvention_ai_auth_shim import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, Header, HTTPException

from execution_service.routers.execute import _get_execution_client
from execution_service.routers.journeys import _get_journey_store
from execution_service.utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["planning"])


@router.post("/{journey_id}/plan/attach")
async def attach_plan(
    journey_id: str,
    body: dict[str, Any],
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """
    Attach plan + execution payload to the journey and advance to PLAN_READY.

    Body:
      plan: dict          — validated plan object
      execution_payload:  — agent-matching payload (matches list)
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Attach plan - api=POST /v1/journeys/{journey_id}/plan, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    # Verify journey exists
    try:
        await store.get_journey_state(tenant_id=tenant_id, journey_id=journey_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        await client.attach_plan(tenant_id=tenant_id, journey_id=journey_id, data=body)
    except Exception as exc:
        logger.error(f"attach_plan failed for {journey_id}: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

    return {"journey_id": journey_id, "status": "PLAN_READY"}


@router.post("/{journey_id}/plan/approve")
async def approve_plan(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """Approve the plan — advance from THINKING/PLAN_READY to APPROVED."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Approve plan - api=POST /v1/journeys/{journey_id}/plan/approve, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    try:
        state = await store.get_journey_state(
            tenant_id=tenant_id, journey_id=journey_id
        )
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    current_status = state.get("status")
    if current_status not in ("THINKING", "PLAN_READY"):
        raise HTTPException(
            status_code=409,
            detail=(
                f"Cannot approve journey {journey_id} in status '{current_status}'. "
                "Expected THINKING or PLAN_READY."
            ),
        )

    try:
        await client.approve_plan(tenant_id=tenant_id, journey_id=journey_id)
    except Exception as exc:
        logger.error(f"approve_plan failed for {journey_id}: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

    # Verify transition actually happened; signal may be ignored by workflow guards.
    new_state = await store.get_journey_state(
        tenant_id=tenant_id, journey_id=journey_id
    )
    if new_state.get("status") != "APPROVED":
        raise HTTPException(
            status_code=409,
            detail=(
                f"Approve was ignored. Journey {journey_id} is still in "
                f"status '{new_state.get('status')}'."
            ),
        )

    return {"journey_id": journey_id, "status": "APPROVED"}


@router.post("/{journey_id}/plan/reject")
async def reject_plan(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """Reject the plan — revert from PLAN_READY to THINKING."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Reject plan - api=POST /v1/journeys/{journey_id}/plan/reject, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    try:
        await store.get_journey_state(tenant_id=tenant_id, journey_id=journey_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        await client.reject_plan(tenant_id=tenant_id, journey_id=journey_id)
    except Exception as exc:
        logger.error(f"reject_plan failed for {journey_id}: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

    return {"journey_id": journey_id, "status": "THINKING"}


@router.post("/{journey_id}/plan/replan")
async def reject_for_replan(
    journey_id: str,
    body: dict[str, Any],
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """
    Reject plan with clarification notes — revert to THINKING.

    Body (all optional):
      pending_questions_xml: str
      clarification_answers: str
      clarification_round: int
      notes: str
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Replan - api=POST /v1/journeys/{journey_id}/plan/replan, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    try:
        await store.get_journey_state(tenant_id=tenant_id, journey_id=journey_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        await client.reject_for_replan(
            tenant_id=tenant_id, journey_id=journey_id, updates=body
        )
    except Exception as exc:
        logger.error(f"reject_for_replan failed for {journey_id}: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

    return {"journey_id": journey_id, "status": "THINKING"}


@router.post("/{journey_id}/plan/thinking-state")
async def update_thinking_state(
    journey_id: str,
    body: dict[str, Any],
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """
    Update clarification metadata without changing status.

    Body (all optional):
      pending_questions_xml: str
      clarification_answers: str
      clarification_round: int
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Update thinking state - api=POST /v1/journeys/{journey_id}/plan/thinking-state, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    try:
        await store.get_journey_state(tenant_id=tenant_id, journey_id=journey_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        await client.update_thinking_state(
            tenant_id=tenant_id, journey_id=journey_id, updates=body
        )
    except Exception as exc:
        logger.error(
            f"update_thinking_state failed for {journey_id}: {exc}", exc_info=True
        )
        raise HTTPException(status_code=500, detail=str(exc))

    return {"journey_id": journey_id, "status": "ok"}


@router.post("/{journey_id}/plan/indicative-context")
async def set_indicative_context(
    journey_id: str,
    body: dict[str, Any],
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """Persist indicative journey metadata in workflow state for retrieval decisions."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    if "has_sa_plan" not in body:
        raise HTTPException(status_code=400, detail="'has_sa_plan' field is required")

    logger.info(
        "Set indicative context - api=POST /v1/journeys/{journey_id}/plan/indicative-context, journey: %s, tenant: %s, context: %s, trace_id: %s",
        journey_id, tenant_id, body, trace_id,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    try:
        await store.get_journey_state(tenant_id=tenant_id, journey_id=journey_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        await client.set_indicative_context(
            tenant_id=tenant_id, journey_id=journey_id, context=body
        )
    except Exception as exc:
        logger.error(
            f"set_indicative_context failed for {journey_id}: {exc}", exc_info=True
        )
        raise HTTPException(status_code=500, detail=str(exc))

    return {"journey_id": journey_id, "status": "ok"}


@router.post("/{journey_id}/plan/complete")
async def complete_planning(
    journey_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
) -> dict[str, Any]:
    """Mark planning as COMPLETE after all execution steps finish."""
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Complete planning - api=POST /v1/journeys/{journey_id}/plan/complete, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    client = _get_execution_client()
    store = _get_journey_store()

    try:
        await store.get_journey_state(tenant_id=tenant_id, journey_id=journey_id)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    try:
        await client.complete_planning(tenant_id=tenant_id, journey_id=journey_id)
    except Exception as exc:
        logger.error(f"complete_planning failed for {journey_id}: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))

    return {"journey_id": journey_id, "status": "COMPLETE"}
