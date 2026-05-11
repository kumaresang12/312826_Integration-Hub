"""
Codegen session management endpoints.

Provides a lightweight approve endpoint so the Canvas extension can signal
plan approval directly — without having to re-POST to /v1/chat/completions.
This mirrors the folder-picker pattern: the existing SSE stream stays open
and the approval just unblocks the waiting queue.
"""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/codegen", tags=["codegen"])


@router.post("/{codegen_id}/approve", status_code=200)
async def approve_codegen_plan(
    codegen_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
):
    """
    Signal approval for a pending codegen plan.

    The Canvas extension calls this endpoint when the user clicks Approve on
    the GwpPlanCard.  IH finds the active session via the codegen_id secondary
    index and puts a signal on the approval queue, unblocking the suspended
    _call_codegen_stream coroutine without any new LLM round-trip.

    The original SSE connection stays open — the stream simply resumes.
    """
    from executor.genwizard_executor_service import (
        _codegen_id_to_conv,
        _codegen_sessions,
    )

    conversation_id = _codegen_id_to_conv.get(codegen_id)
    if not conversation_id:
        logger.warning(
            "[CODEGEN_APPROVE] Unknown codegen_id=%s — no active session found",
            codegen_id,
        )
        raise HTTPException(
            status_code=404,
            detail=f"No active codegen session for codegen_id={codegen_id}",
        )

    session = _codegen_sessions.get(conversation_id)
    if not session:
        logger.warning(
            "[CODEGEN_APPROVE] codegen_id=%s maps to conversation_id=%s but session not found",
            codegen_id,
            conversation_id,
        )
        raise HTTPException(
            status_code=404,
            detail=f"Codegen session for conversation_id={conversation_id} no longer active",
        )

    queue = session.get("queue")
    if queue is None:
        raise HTTPException(status_code=500, detail="Session queue missing")

    queue.put_nowait({"approved": True})
    logger.info(
        "[CODEGEN_APPROVE] Approval signalled — codegen_id=%s conversation_id=%s",
        codegen_id,
        conversation_id,
    )
    return {"status": "approved", "codegen_id": codegen_id}
