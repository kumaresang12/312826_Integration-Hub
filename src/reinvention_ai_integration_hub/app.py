"""
Journey Builder API - Production Setup
Streamable HTTP endpoint with MCP backend
"""

import sys
from pathlib import Path

# Add src directory to Python path to ensure imports work
# This allows the app to be run from any directory (local, Docker, etc.)
# When uvicorn runs "src.reinvention_ai_integration_hub.app:app", it adds the working directory to sys.path,
# but we need the reinvention_ai_integration_hub directory itself for absolute imports like "from services.xxx"
src_path = Path(__file__).parent.resolve()  # /app/src/reinvention_ai_integration_hub/
parent_src_path = src_path.parent  # /app/src/

# Add both paths so all import styles resolve correctly:
# - "from core.xxx" style  → needs reinvention_ai_integration_hub/ on sys.path
# - "from reinvention_ai_integration_hub.xxx" style → needs src/ on sys.path
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

if str(parent_src_path) not in sys.path:
    sys.path.insert(0, str(parent_src_path))

import logging
import os

from core.temporal_bootstrapper import TemporalBootstrapper
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from auth.user_profile import router as user_profile_router  # TEMPORARY: remove when real org-DB profile API is wired in
from routers.chat import router as chat_router
from routers.evaluation import router as evaluation_router
from routers.execute import router as execute_router
from routers.health import router as health_router
from routers.models import router as models_router

# Configure logging — read LOG_LEVEL from environment, default to INFO
log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)

logging.basicConfig(
    level=log_level, 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Journey Builder API",
    description="Production-grade Streamable HTTP API with MCP backend",
    version="1.0.0",
)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(evaluation_router)
app.include_router(models_router)
app.include_router(execute_router)
app.include_router(user_profile_router)  # TEMPORARY: remove when real org-DB profile API is wired in


# ---------------------------------------------------------------------------
# Temporal executor (optional – controlled by EXECUTOR_BACKEND env var)
# ---------------------------------------------------------------------------
_temporal_bootstrapper = TemporalBootstrapper()


@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup"""
    logger.info("Starting Journey Builder API...")
    logger.info("Connecting to PostgreSQL for tenant configuration...")

    await _temporal_bootstrapper.bootstrap()

    if _temporal_bootstrapper.client:
        app.state.temporal_client = _temporal_bootstrapper.client

    logger.info("Journey Builder API ready")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown"""
    await _temporal_bootstrapper.shutdown()

    # Close database connections
    from services.agent_registry_service import get_agent_registry_service
    try:
        get_agent_registry_service().close()
    except Exception as e:
        logger.warning(f"Error closing agent registry service: {e}")

    from tenantconfig.database import engine
    try:
        engine.dispose()
    except Exception as e:
        logger.warning(f"Error disposing database engine: {e}")

    logger.info("Journey Builder API shutdown complete")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.detail,
                "type": "http_error",
                "code": exc.status_code,
            }
        },
    )


@app.post("/providers/register")
async def providers_register_compat():
    """Canvas compatibility endpoint.

    The local Journey Builder backend does not require dynamic provider
    registration. Return a stable no-op response instead of 405 so legacy
    frontend flows continue without errors.
    """
    return {
        "status": "ok",
        "message": "providers/register is a no-op in local Journey Builder mode",
    }


# Mount static files (test-chat.html, etc.) - MUST be last to not intercept API routes
# Get project root by going up 3 directories from app.py location
app_file = Path(__file__).resolve()
project_root = app_file.parents[
    2
]  # app.py -> reinvention_ai_integration_hub -> src -> integration-hub

if project_root.exists():
    logger.info(f"✅ Mounting static files from: {project_root}")
    app.mount("/", StaticFiles(directory=str(project_root), html=True), name="static")
else:
    logger.error(f"❌ Static files directory not found: {project_root}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
