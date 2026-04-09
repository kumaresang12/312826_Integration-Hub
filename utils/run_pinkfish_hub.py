"""Minimal standalone Pinkfish MCP hub.

Mounts the Pinkfish FastMCP server at /v2/_pinkfish_mcp so that LiteLLM
running in Docker can reach it at:
  http://host.docker.internal:8787/v2/_pinkfish_mcp/mcp

Usage:
    source .venv/bin/activate
    python utils/run_pinkfish_hub.py
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Allow imports from the project root (so utils.pinkfish.server resolves)
sys.path.insert(0, str(Path(__file__).parent.parent))

import uvicorn
from fastapi import FastAPI

from utils.pinkfish.server import (
    create_pinkfish_mcp_server,
    load_pinkfish_tools,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
_log = logging.getLogger(__name__)

HOST = os.environ.get("INTEGRATION_HUB_HOST", "0.0.0.0") or "0.0.0.0"
PORT = int(os.environ.get("INTEGRATION_HUB_PORT", "8787"))

# Build pinkfish FastMCP server and its ASGI app
pinkfish_mcp = create_pinkfish_mcp_server()
pinkfish_http_app = pinkfish_mcp.http_app(stateless_http=True, path="/mcp", json_response=True)
_pinkfish_lifespan = pinkfish_http_app.lifespan


@asynccontextmanager
async def lifespan(app: FastAPI):
    _log.info("Loading Pinkfish tools…")
    total = await load_pinkfish_tools(pinkfish_mcp)
    _log.info("Pinkfish proxy ready — %d tools registered", total)

    async with _pinkfish_lifespan(pinkfish_http_app):
        yield

    _log.info("Pinkfish hub shutdown")


app = FastAPI(title="Pinkfish MCP Hub", lifespan=lifespan, root_path="/riai/integration-hub-v3-pinkfish")
app.mount("/v2/_pinkfish_mcp", pinkfish_http_app)


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
