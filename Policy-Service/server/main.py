"""FastAPI application for the Common Policy Engine."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
from .routers import evaluate, policies, scan
from .seed import seed_defaults
from . import store

logger = logging.getLogger(__name__)
UI_DIR = Path(__file__).resolve().parent.parent / "ui"


@asynccontextmanager
async def _lifespan(_: FastAPI):
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    await store.init_store()
    if settings.seed_on_startup:
        await seed_defaults()
    yield
    await store.shutdown_store()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Common Policy Engine",
        version="1.0.0",
        description="Policy template management and execution for EM, IH, Canvas.",
        lifespan=_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "policy-engine"}

    if UI_DIR.is_dir():
        @app.get("/")
        async def ui_root() -> FileResponse:
            return FileResponse(
                UI_DIR / "index.html",
                headers={"Cache-Control": "no-store, must-revalidate"},
            )

    app.include_router(policies.router)
    app.include_router(evaluate.router)
    app.include_router(scan.router)
    return app


app = create_app()
