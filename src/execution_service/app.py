"""
Execution Service — FastAPI Application
========================================

Standalone execution service for journey workflows.
Uses Temporal as the sole persistence and orchestration backend.
Uses the ``execution`` namespace for clean separation from JB planning workflows.

This module can be:
1. Mounted as a sub-application in the main JB app (current mode)
2. Run as a standalone server with its own Dockerfile (future)
"""

import logging
import os

from fastapi import APIRouter

from execution_service.routers.context import router as context_router
from execution_service.routers.async_agent_callback import router as async_agent_callback_router
from execution_service.routers.execute import router as execute_router
from execution_service.routers.execute import set_execution_client
from execution_service.routers.health import router as health_router
from execution_service.routers.input import router as input_router
from execution_service.routers.journeys import router as journeys_router
from execution_service.routers.journeys import set_journey_store_service
from execution_service.routers.planning import router as planning_router
from execution_service.routers.steps import router as steps_router
from execution_service.routers.stream import router as stream_router

logger = logging.getLogger(__name__)

_execution_temporal_client = None
_execution_worker = None


def get_shared_temporal_sdk_client():
    """Return the raw Temporal SDK Client from the shared singleton.

    Used by activities to signal workflows without creating a separate connection.
    Returns None if the execution service has not been bootstrapped yet.
    """
    if _execution_temporal_client is None:
        return None
    return _execution_temporal_client._get_client()


def get_all_routers() -> list[APIRouter]:
    """Return all execution service routers for mounting in the main app."""
    return [
        health_router,
        async_agent_callback_router,
        journeys_router,
        steps_router,
        execute_router,
        stream_router,
        input_router,
        planning_router,
        context_router,
    ]


async def bootstrap_execution_service() -> None:
    """
    Initialise the execution service: connect Temporal client on the
    ``execution`` namespace and wire up the journey store service.

    Called from the main app's on_event("startup") hook.
    """
    backend = os.getenv("EXECUTOR_BACKEND", "local").lower()
    if backend != "temporal":
        logger.info(
            f"Execution service: EXECUTOR_BACKEND={backend} — "
            "Temporal-backed execution service disabled"
        )
        return

    global _execution_temporal_client, _execution_worker

    try:
        from execution_service.core.temporal_client import (
            EXECUTION_NAMESPACE,
            ExecutionServiceTemporalClient,
        )
        from execution_service.core.worker import ExecutionServiceWorker
        from execution_service.services.journey_store import JourneyStoreService

        # Connect to Temporal on the execution namespace
        client = ExecutionServiceTemporalClient()
        temporal_host = os.getenv("EXECUTOR_TEMPORAL_ADDRESS", "localhost:7233")
        host, _, port_str = temporal_host.partition(":")
        port = int(port_str) if port_str else 7233
        namespace = os.getenv("EXECUTION_TEMPORAL_NAMESPACE", EXECUTION_NAMESPACE)

        await client.connect(host=host, port=port, namespace=namespace)

        # Start execution workers: journey-store queue + per-tenant execution queues
        tenant_ids: list[str] = []
        try:
            from reinvention_ai_integration_hub.repositories.tenant_config_repository import (
                TenantConfigRepository,
            )

            repo = TenantConfigRepository()
            if hasattr(repo, "get_all_tenant_ids"):
                tenant_ids = repo.get_all_tenant_ids()
        except Exception as e:
            logger.warning(f"Execution service: could not load tenant IDs: {e}")

        worker = ExecutionServiceWorker()
        await worker.start(client=client._get_client(), tenant_ids=tenant_ids or None)

        # Wire up services
        store_service = JourneyStoreService(temporal_client=client)
        set_journey_store_service(store_service)
        set_execution_client(client)

        _execution_temporal_client = client
        _execution_worker = worker

        logger.info(
            f"Execution service initialised (namespace={namespace}, "
            f"host={host}:{port})"
        )

    except Exception as e:
        logger.error(f"Failed to bootstrap execution service: {e}", exc_info=True)
        logger.warning("Execution service endpoints will return 503")


async def shutdown_execution_service() -> None:
    """Stop execution worker and disconnect Temporal client."""
    global _execution_temporal_client, _execution_worker

    try:
        if _execution_worker and _execution_worker.is_running:
            await _execution_worker.stop()
    except Exception as e:
        logger.warning(f"Execution service worker shutdown failed: {e}")

    try:
        if _execution_temporal_client and _execution_temporal_client.is_connected:
            await _execution_temporal_client.disconnect()
    except Exception as e:
        logger.warning(f"Execution service Temporal disconnect failed: {e}")

    _execution_worker = None
    _execution_temporal_client = None
    logger.info("Execution service shutdown complete")
