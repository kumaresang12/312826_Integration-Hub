"""Health and root endpoints."""

import os
from datetime import datetime

from Common_Utility.reinvention_ai_auth_shim import TokenClaims, get_token_claims
from fastapi import APIRouter, Depends

router = APIRouter()


@router.get("/")
async def root(token_claims: TokenClaims = Depends(get_token_claims)):
    """API information endpoint."""
    return {
        "service": "Journey Builder API",
        "status": "healthy",
        "version": "1.0.0",
        "architecture": "Multi-tenant with MCP backend",
        "endpoints": {
            "health": "/health",
            "chat": "/v1/chat/completions",
            "chat_stream": "/v1/chat/completions/stream",
        },
    }


@router.get("/health")
async def health_check(token_claims: TokenClaims = Depends(get_token_claims)):
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Journey Builder API",
        "eval_mode": os.getenv("EVAL_MODE", "false").lower() == "true",
    }
