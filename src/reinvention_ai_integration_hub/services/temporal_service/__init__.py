"""
Temporal Service

Shared Temporal server infrastructure for the Integration Hub.
Provides the connection singleton and docker-compose for the Temporal server
so that any service (executor, planner, agent-matcher, etc.) can connect to
the same server instance.

Controlled by the ``EXECUTOR_BACKEND`` environment variable:
- ``EXECUTOR_BACKEND=local``    → services still idle; each consumer falls back to in-process
- ``EXECUTOR_BACKEND=temporal`` → connect this client + start service-specific workers

Public API
----------
- ``TemporalClientWrapper``      – connects to / interacts with the Temporal server
- ``get_temporal_client()``      – retrieve the process-level singleton client
- ``set_temporal_client()``      – set the singleton (called by each service's app.py)
- ``get_temporal_worker()``      – retrieve the process-level singleton worker
- ``set_temporal_worker()``      – set the singleton (called by each service's app.py)

Docker infrastructure
---------------------
Start the shared Temporal server with:
    podman-compose -f src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml up -d

See README.md in this directory for full usage instructions.
"""

from typing import TYPE_CHECKING

from .client import TemporalClientWrapper

if TYPE_CHECKING:
    from services.temporal_planning.worker import PlanningTemporalWorker

__all__ = [
    "TemporalClientWrapper",
    "get_temporal_client",
    "get_temporal_worker",
    "set_temporal_client",
    "set_temporal_worker",
]

# ---------------------------------------------------------------------------
# Process-level singletons – set by each service's app.py during startup.
# These are module-level globals so any import of this module gets the same
# singleton regardless of which service set them.
# ---------------------------------------------------------------------------
_temporal_client: "TemporalClientWrapper | None" = None
_temporal_worker: "PlanningTemporalWorker | None" = None


def get_temporal_client() -> "TemporalClientWrapper | None":
    """Return the connected Temporal client singleton, or None if not initialised."""
    return _temporal_client


def set_temporal_client(client: "TemporalClientWrapper") -> None:
    """Store the Temporal client singleton (called by app.py on startup)."""
    global _temporal_client
    _temporal_client = client


def get_temporal_worker() -> "PlanningTemporalWorker | None":
    """Return the embedded worker singleton, or None if not initialised."""
    return _temporal_worker


def set_temporal_worker(worker: "PlanningTemporalWorker") -> None:
    """Store the embedded worker singleton (called by app.py on startup)."""
    global _temporal_worker
    _temporal_worker = worker
