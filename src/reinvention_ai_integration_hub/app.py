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

from Common_Utility.reinvention_ai_auth_shim import AuthShimMiddleware
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from utils.control_team_event_emitter import emit_http_error_event, emit_internal_error_event
from routers.chat import router as chat_router
from routers.evaluation import router as evaluation_router
from routers.health import router as health_router
from routers.models import router as models_router
from routers.agents import router as agents_router

# Execution Service — co-located mode: mount all execution routes directly.
# When moving to a separate container, remove these three lines and run
# start_execution_service.py independently.
from execution_service.app import (
    bootstrap_execution_service,
    get_all_routers as get_execution_routers,
    shutdown_execution_service,
)

# Ask AI Service — co-located mode: mount all Ask AI routes directly.
# When moving to a separate container, remove these lines and run
# start_askai_service.py independently.
from askai_service.app import (
    bootstrap_askai_service,
    get_all_routers as get_askai_routers,
    shutdown_askai_service,
)

# Configure logging — read LOG_LEVEL from environment, default to INFO
log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)

logging.basicConfig(
    level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
# basicConfig is a no-op when uvicorn has already attached handlers.
# Explicitly set the level on the root logger and all existing handlers
# so LOG_LEVEL=DEBUG is always honoured regardless of startup order.
logging.getLogger().setLevel(log_level)
for _handler in logging.getLogger().handlers:
    _handler.setLevel(log_level)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Journey Builder API",
    description="Production-grade Streamable HTTP API with MCP backend",
    version="1.0.0",
)

# Add auth shim first so CORS wraps early auth failures with CORS headers.
app.add_middleware(AuthShimMiddleware)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers — Journey Builder
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(evaluation_router)
app.include_router(models_router)
app.include_router(agents_router)

# Include routers — Execution Service (co-located)
for _exec_router in get_execution_routers():
    app.include_router(_exec_router)

# Include routers — Ask AI Service (co-located)
for _askai_router in get_askai_routers():
    app.include_router(_askai_router)


# ---------------------------------------------------------------------------
# Temporal bootstrapper removed — JB no longer connects to Temporal directly.
# All planning state is managed via Execution Service HTTP APIs.
# ---------------------------------------------------------------------------


def _run_migrations() -> None:
    """Run Alembic migrations only when schema is not already at head."""
    from alembic import command
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import create_engine, text

    project_root = Path(__file__).resolve().parent.parent.parent
    alembic_ini = project_root / "alembic.ini"
    database_url = os.environ["DATABASE_URL"]
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option("sqlalchemy.url", database_url)

    script = ScriptDirectory.from_config(alembic_cfg)
    head_revisions = {rev for rev in script.get_heads() if rev}

    current_revisions = set()
    engine = create_engine(database_url)
    try:
        with engine.connect() as conn:
            version_table = conn.execute(
                text("SELECT to_regclass('public.alembic_version')")
            ).scalar()
            if version_table:
                rows = conn.execute(text("SELECT version_num FROM alembic_version"))
                current_revisions = {row[0] for row in rows if row[0]}
    finally:
        engine.dispose()

    if current_revisions == head_revisions and head_revisions:
        logger.info("Alembic schema is already at head. No migrations to apply.")
        return

    logger.info("Running Alembic migrations (upgrade head)...")
    command.upgrade(alembic_cfg, "head")
    logger.info("Alembic migrations completed successfully.")


@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup"""
    logger.info("Starting Journey Builder API...")
    logger.info("Connecting to PostgreSQL for tenant configuration...")

    run_alembic_on_startup = (
        os.getenv("RUN_ALEMBIC_ON_STARTUP", "true").strip().lower() == "true"
    )
    mock_config_enabled = os.getenv("MOCK_CONFIG", "false").strip().lower() == "true"
    if mock_config_enabled:
        logger.info("MOCK_CONFIG=true; skipping Alembic migrations.")
    elif run_alembic_on_startup:
        _run_migrations()
    else:
        logger.info("RUN_ALEMBIC_ON_STARTUP=false; skipping in-app Alembic migrations.")

    # Bootstrap Execution Service (Temporal connection on ``execution`` namespace)
    await bootstrap_execution_service()

    # Bootstrap Ask AI Service (warm config cache)
    await bootstrap_askai_service()

    logger.info("Journey Builder API ready")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown"""
    await shutdown_execution_service()
    await shutdown_askai_service()

    # Close execution service HTTP client
    from services.execution_service_client import close_execution_service_client

    try:
        await close_execution_service_client()
    except Exception as e:
        logger.warning(f"Error closing execution service client: {e}")

    # Close database connections
    from services.agent_registry_service import get_agent_registry_service

    try:
        get_agent_registry_service().close()
    except Exception as e:
        logger.warning(f"Error closing agent registry service: {e}")

    from services.redis_llm_cache_service import get_llm_cache_service

    try:
        get_llm_cache_service().close()
    except Exception as e:
        logger.warning(f"Error closing Redis LLM cache service: {e}")

    from tenantconfig.database import engine

    try:
        engine.dispose()
    except Exception as e:
        logger.warning(f"Error disposing database engine: {e}")

    logger.info("Journey Builder API shutdown complete")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler"""
    if not getattr(request.state, "hub_error_emitted", False):
        request.state.hub_error_emitted = True
        emit_http_error_event(
            status_code=exc.status_code,
            error_name=exc.__class__.__name__,
            error_message=str(exc.detail),
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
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


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch unexpected errors and emit hub.internal.error."""
    logger.error("Unhandled exception in request processing", exc_info=True)
    if not getattr(request.state, "hub_error_emitted", False):
        request.state.hub_error_emitted = True
        emit_internal_error_event(
            error_name=exc.__class__.__name__,
            error_message=str(exc),
            trace_id=request.headers.get("trace-id"),
            endpoint=request.url.path,
            method=request.method,
        )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": str(exc),
                "type": "internal_error",
                "code": 500,
                
            }
        },
    )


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
