"""
Startup script for the Execution Service (standalone)

Run this to start the execution service as an independent FastAPI server.
The execution service manages journey CRUD, execution workflows, and HITL
signals via Temporal.

Requires Temporal to be running when EXECUTOR_BACKEND=temporal.

Usage:
    python start_execution_service.py

Environment variables:
    EXECUTION_SERVICE_HOST  — bind host (default: 0.0.0.0)
    EXECUTION_SERVICE_PORT  — bind port (default: 8001)
    EXECUTOR_BACKEND        — "temporal" to enable Temporal (default: "local")
    EXECUTOR_TEMPORAL_ADDRESS — Temporal gRPC address (default: localhost:7233)
    EXECUTION_TEMPORAL_NAMESPACE — Temporal namespace (default: execution)
"""

import os
import socket
import sys
from pathlib import Path

# Add src paths so both execution_service and executor modules resolve
src_path = Path(__file__).parent / "src"
ih_path = src_path / "reinvention_ai_integration_hub"
sys.path.insert(0, str(src_path))
sys.path.insert(0, str(ih_path))

from dotenv import load_dotenv

load_dotenv()


def _temporal_address() -> tuple[str, int]:
    raw = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
    host, _, port_str = raw.partition(":")
    return host, int(port_str or 7233)


def _is_temporal_reachable(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex((host, port)) == 0


def check_temporal() -> None:
    if os.getenv("EXECUTOR_BACKEND", "local").lower() != "temporal":
        return
    host, port = _temporal_address()
    if _is_temporal_reachable(host, port):
        print(f"[execution-service] Temporal running at {host}:{port} ✓")
    else:
        print(
            f"[execution-service] WARNING: Temporal not reachable at {host}:{port}.\n"
            f"[execution-service] Start it first before running the execution service."
        )


# ---------------------------------------------------------------------------
# Build the standalone FastAPI app
# ---------------------------------------------------------------------------
import logging

from Common_Utility.reinvention_ai_auth_shim import AuthShimMiddleware
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from execution_service.app import (
    bootstrap_execution_service,
    get_all_routers,
    shutdown_execution_service,
)

log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)
logging.basicConfig(
    level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

app = FastAPI(
    title="Execution Service API",
    description="Standalone execution service for journey workflows",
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
    await bootstrap_execution_service()
    logging.getLogger(__name__).info("Execution Service ready")


@app.on_event("shutdown")
async def shutdown():
    await shutdown_execution_service()
    logging.getLogger(__name__).info("Execution Service shutdown complete")


if __name__ == "__main__":
    import uvicorn

    check_temporal()

    host = os.getenv("EXECUTION_SERVICE_HOST", "0.0.0.0")
    port = int(os.getenv("EXECUTION_SERVICE_PORT", "8001"))

    print(f"[execution-service] Starting on {host}:{port}")
    uvicorn.run(
        "start_execution_service:app",
        host=host,
        port=port,
        reload=False,
        log_level=log_level_str.lower(),
    )
