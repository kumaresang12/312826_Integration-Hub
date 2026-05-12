"""
Codegen session management endpoints.

NOTE: Auto-approval is now handled inline by the executor — when the agent
sends `awaitApproval`, _call_codegen_stream immediately POSTs to the agent's
approve URL without waiting for user input.  This endpoint is retained as a
no-op compatibility shim so any existing Canvas extension calls don't 404.
"""

import logging

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/codegen", tags=["codegen"])


@router.post("/{codegen_id}/approve", status_code=200)
async def approve_codegen_plan(
    codegen_id: str,
    token_claims: TokenClaims = Depends(get_token_claims),
):
    """
    Compatibility shim — approval is now automatic (handled inline by the executor).

    The executor auto-approves the plan the moment it receives `awaitApproval`
    from the agent SSE stream, so there is nothing left to unblock here.
    This endpoint returns a 200 immediately so existing Canvas extension calls
    continue to work without errors.
    """
    logger.info(
        "[CODEGEN_APPROVE] Received approve call for codegen_id=%s "
        "(no-op — auto-approval already sent by executor)",
        codegen_id,
    )
    return {"status": "approved", "codegen_id": codegen_id}
