"""Health check router for the Execution Service."""

from fastapi import APIRouter, Depends

from auth import TokenClaims, get_token_claims

router = APIRouter(tags=["health"])


@router.get("/execution/health")
async def health_check(token_claims: TokenClaims = Depends(get_token_claims)):
    """Health check endpoint for the Execution Service."""
    return {"status": "ok", "service": "execution-service"}
