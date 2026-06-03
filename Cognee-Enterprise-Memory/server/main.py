"""FastAPI application factory for Cognee Enterprise Memory."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .routers import collections
from .store import init_store, shutdown_store
from .upstream import shutdown_upstream

logger = logging.getLogger(__name__)

UI_DIR = Path(__file__).resolve().parent.parent / "ui"


@asynccontextmanager
async def _lifespan(_: FastAPI):
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    # Raise Starlette/anyio sync-endpoint threadpool so background sync work
    # (e.g. JSON store writes, file IO) doesn't starve under load.
    try:
        from anyio import to_thread
        to_thread.current_default_thread_limiter().total_tokens = settings.anyio_threads
    except Exception as exc:  # noqa: BLE001
        logger.warning("could not raise anyio threadpool: %s", exc)
    logger.info(
        "Cognee Enterprise Memory starting — upstream=%s anyio_threads=%d",
        settings.upstream_url, settings.anyio_threads,
    )
    await init_store()
    yield
    await shutdown_store()
    await shutdown_upstream()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Cognee Enterprise Memory",
        version="0.1.0",
        description="Collection management + knowledge-graph visualisation directly over upstream Cognee.",
        lifespan=_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(collections.router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "upstream": settings.upstream_url}

    # Serve UI (single index.html + any future assets)
    if UI_DIR.exists():
        app.mount("/static", StaticFiles(directory=UI_DIR), name="static")

        @app.get("/")
        async def root() -> FileResponse:
            return FileResponse(UI_DIR / "index.html")

    return app


app = create_app()
