"""
Execution Service Core — Temporal client, workflows, and bootstrapping.
"""

__all__ = [
    "EXECUTION_NAMESPACE",
    "EXECUTION_TASK_QUEUE_PREFIX",
    "ExecutionServiceTemporalClient",
    "ExecutionServiceWorker",
    "JOURNEY_STORE_TASK_QUEUE",
    "JourneyStoreWorkflow",
]


def __getattr__(name: str):
    """Lazy exports to keep workflow sandbox imports minimal and deterministic."""
    if name == "JourneyStoreWorkflow":
        from execution_service.core.journey_store_workflow import JourneyStoreWorkflow

        return JourneyStoreWorkflow

    if name in {
        "EXECUTION_NAMESPACE",
        "EXECUTION_TASK_QUEUE_PREFIX",
        "JOURNEY_STORE_TASK_QUEUE",
        "ExecutionServiceTemporalClient",
    }:
        from execution_service.core.temporal_client import (
            EXECUTION_NAMESPACE,
            EXECUTION_TASK_QUEUE_PREFIX,
            JOURNEY_STORE_TASK_QUEUE,
            ExecutionServiceTemporalClient,
        )

        return {
            "EXECUTION_NAMESPACE": EXECUTION_NAMESPACE,
            "EXECUTION_TASK_QUEUE_PREFIX": EXECUTION_TASK_QUEUE_PREFIX,
            "JOURNEY_STORE_TASK_QUEUE": JOURNEY_STORE_TASK_QUEUE,
            "ExecutionServiceTemporalClient": ExecutionServiceTemporalClient,
        }[name]

    if name == "ExecutionServiceWorker":
        from execution_service.core.worker import ExecutionServiceWorker

        return ExecutionServiceWorker

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
