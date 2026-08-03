"""
Startup script for the Ask AI Service (standalone)

Run this to start Ask AI as an independent FastAPI server exposing the
streaming ``POST /v1/ask-ai/stream`` endpoint. It retrieves context from
Enterprise Memory and streams an LLM answer via Server-Sent Events.

Usage:
    python start_askai_service.py

Environment variables:
    ASKAI_SERVICE_HOST  — bind host (default: 0.0.0.0)
    ASKAI_SERVICE_PORT  — bind port (default: 8004)
    ASKAI_EM_BASE_URL   — Enterprise Memory base URL
    ASKAI_EM_SEARCH_PATH— EM search path (default: /api/v1/search)
    ASKAI_MODEL         — LLM model (falls back to CHAT_MODEL, then "auto")
    LITELLM_PROXY_URL   — LiteLLM proxy endpoint (env fallback for LLM calls)
"""

import os
import sys
from pathlib import Path

# Add src (for `askai_service.*`) and the Integration Hub package dir (for the
# shared `auth`, `utils`, `repositories` modules) to sys.path.
repo_root = Path(__file__).parent.resolve()
src_path = repo_root / "src"
ih_path = src_path / "reinvention_ai_integration_hub"
for _p in (src_path, ih_path):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from dotenv import load_dotenv

load_dotenv()

import logging

from auth import AuthShimMiddleware
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from askai_service.app import (
    bootstrap_askai_service,
    get_all_routers,
    shutdown_askai_service,
)

log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)
logging.basicConfig(
    level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

app = FastAPI(
    title="Ask AI Service API",
    description="Standalone Ask AI service — EM-grounded streaming answers",
    version="1.0.0",
)

app.add_middleware(AuthShimMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in get_all_routers():
    app.include_router(router)


@app.on_event("startup")
async def startup():
    await bootstrap_askai_service()
    logging.getLogger(__name__).info("Ask AI Service ready")


@app.on_event("shutdown")
async def shutdown():
    await shutdown_askai_service()
    logging.getLogger(__name__).info("Ask AI Service shutdown complete")


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("ASKAI_SERVICE_HOST", "0.0.0.0")
    port = int(os.getenv("ASKAI_SERVICE_PORT", "8004"))
    reload_enabled = os.getenv("APP_RELOAD", "true").lower() == "true"
    uvicorn.run(
        "start_askai_service:app",
        host=host,
        port=port,
        reload=reload_enabled,
        log_level=log_level_str.lower(),
    )
