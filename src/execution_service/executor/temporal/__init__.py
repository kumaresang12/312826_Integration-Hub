"""
Temporal Executor Package

Provides durable workflow-based execution as an alternative to the local
in-process executor.  Controlled by the ``EXECUTOR_BACKEND`` environment variable:

- ``EXECUTOR_BACKEND=local``    → original in-process executor (default)
- ``EXECUTOR_BACKEND=temporal`` → Temporal workflow executor

Public API
----------
- ``TemporalClientWrapper``          – re-exported from services.temporal_service (shared infra)
- ``TemporalExecutionStreamHelper``  – drop-in replacement for ``ExecutionStreamHelper``
- ``EmbeddedTemporalWorker``         – background worker running inside ih-server
- ``JourneyExecutionWorkflow``       – the Temporal workflow definition
- ``resolve_and_execute_step``       – the Temporal activity definition

Singletons (get/set_temporal_client/worker) have moved to services.temporal_service
so that future services (planner, agent-matcher, etc.) can share the same
Temporal server without depending on executor internals.
"""

from typing import TYPE_CHECKING

# Lazy imports for modules that have problematic dependencies
# These are only imported when actually used (not during worker validation)
if TYPE_CHECKING:
    from services.temporal_service import TemporalClientWrapper

    from .client import ExecutorTemporalClient
    from .stream_helper import TemporalExecutionStreamHelper
    from .worker import EmbeddedTemporalWorker

__all__ = [
    "EmbeddedTemporalWorker",
    "ExecutorTemporalClient",
    "JourneyExecutionWorkflow",
    "PlanningWorkflow",
    "TemporalClientWrapper",
    "TemporalExecutionStreamHelper",
    "resolve_and_execute_step",
]


# Provide module-level access with lazy loading
def __getattr__(name: str):
    """Lazy load modules on first access to avoid pulling in problematic dependencies during worker validation."""
    if name == "JourneyExecutionWorkflow":
        from .workflow import JourneyExecutionWorkflow

        return JourneyExecutionWorkflow
    if name == "PlanningWorkflow":
        from .planning_workflow import PlanningWorkflow

        return PlanningWorkflow
    if name == "resolve_and_execute_step":
        from .activities import resolve_and_execute_step

        return resolve_and_execute_step
    if name == "ExecutorTemporalClient":
        from .client import ExecutorTemporalClient

        return ExecutorTemporalClient
    if name == "TemporalClientWrapper":
        # TemporalClientWrapper now lives in services.temporal_service; re-export for
        # any existing callers that import it from executor.temporal.
        from services.temporal_service import TemporalClientWrapper

        return TemporalClientWrapper
    if name == "TemporalExecutionStreamHelper":
        from .stream_helper import TemporalExecutionStreamHelper

        return TemporalExecutionStreamHelper
    if name == "EmbeddedTemporalWorker":
        from .worker import EmbeddedTemporalWorker

        return EmbeddedTemporalWorker
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
