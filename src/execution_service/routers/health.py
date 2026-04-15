"""Health check router for the Execution Service."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/execution/health")
async def health_check():
    """Health check endpoint for the Execution Service."""
    return {"status": "ok", "service": "execution-service"}
