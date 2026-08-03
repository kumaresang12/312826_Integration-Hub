"""Ask AI — FastAPI application wiring.

Provides ``get_all_routers()`` so the Ask AI endpoints can be mounted inside the
main Integration Hub app today, and reused by ``start_askai_service.py`` to run
the service standalone later (mirrors ``execution_service.app``).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from askai_service.routers.askai import router as askai_router

logger = logging.getLogger(__name__)


def get_all_routers() -> list[APIRouter]:
    """Return all Ask AI routers for mounting in a FastAPI app."""
    return [askai_router]


async def bootstrap_askai_service() -> None:
    """Warm the Ask AI configuration cache. Safe to call multiple times."""
    try:
        from askai_service.config import load_askai_config

        load_askai_config()
        logger.info("Ask AI service ready")
    except Exception as exc:  # noqa: BLE001 — never block app startup
        logger.warning("Ask AI bootstrap warning: %s", exc)


async def shutdown_askai_service() -> None:
    """No persistent resources to release; present for lifecycle symmetry."""
    logger.info("Ask AI service shutdown complete")
