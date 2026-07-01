"""
Execution Service Temporal Worker

Runs Temporal workers for execution service workflows:
- JourneyStoreWorkflow on queue: execution-journey-store
- JourneyExecutionWorkflow + resolve_and_execute_step on per-tenant execution queues
"""

import asyncio
import importlib
import logging
import os
from datetime import timedelta

from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.worker.workflow_sandbox import (
    SandboxedWorkflowRunner,
)

from execution_service.core.journey_store_workflow import JourneyStoreWorkflow
from execution_service.core.temporal_client import (
    EXECUTION_TASK_QUEUE_PREFIX,
    JOURNEY_STORE_TASK_QUEUE,
)

logger = logging.getLogger(__name__)


class ExecutionServiceWorker:
    """Manage Temporal workers for execution-service queues."""

    def __init__(self) -> None:
        self._workers: list[Worker] = []
        self._tasks: list[asyncio.Task] = []
        self._running = False
        self._registered_queues: set[str] = set()
        self._client: Client | None = None
        self._workflow_runner: SandboxedWorkflowRunner | None = None
        self._max_concurrent_activities = int(
            os.getenv("EXECUTOR_WORKER_MAX_CONCURRENT_ACTIVITIES", "10")
        )
        self._max_concurrent_workflow_tasks = int(
            os.getenv("EXECUTOR_WORKER_MAX_CONCURRENT_WORKFLOW_TASKS", "5")
        )

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self, client: Client, tenant_ids: list[str] | None = None) -> None:
        """Start workers on journey-store + execution queues."""
        if self._running:
            logger.warning("ExecutionServiceWorker already running - skipping start")
            return

        # Build execution queues: fallback + per-tenant
        execution_queues: list[str] = []
        default_execution_queue = os.getenv(
            "EXECUTION_TASK_QUEUE", f"{EXECUTION_TASK_QUEUE_PREFIX}-default"
        )
        execution_queues.append(default_execution_queue)

        if tenant_ids:
            for tid in tenant_ids:
                queue_name = f"{EXECUTION_TASK_QUEUE_PREFIX}-{tid}"
                if queue_name not in execution_queues:
                    execution_queues.append(queue_name)

        logger.info(
            "Starting execution service workers: store_queue=%s, execution_queues=%s",
            JOURNEY_STORE_TASK_QUEUE,
            ", ".join(execution_queues),
        )

        self._workflow_runner = SandboxedWorkflowRunner()

        self._client = client

        # Worker 1: Journey store workflow queue
        self._start_worker_for_queue(
            queue=JOURNEY_STORE_TASK_QUEUE, worker_type="store"
        )

        # Worker N: Journey execution queues
        for queue in execution_queues:
            self._start_worker_for_queue(queue=queue, worker_type="execution")

        self._running = True
        logger.info("Execution service workers started")

    def _start_worker_for_queue(self, queue: str, worker_type: str) -> None:
        if self._client is None or self._workflow_runner is None:
            raise RuntimeError("Worker not initialised with client/workflow runner")

        # Lazy imports so this module remains importable regardless of sys.path shape.
        activities_mod = importlib.import_module(
            "execution_service.executor.temporal.activities"
        )
        workflow_mod = importlib.import_module(
            "execution_service.executor.temporal.workflow"
        )
        resolve_and_execute_step = activities_mod.resolve_and_execute_step
        finalize_journey_execution = activities_mod.finalize_journey_execution
        JourneyExecutionWorkflow = workflow_mod.JourneyExecutionWorkflow

        if worker_type == "store":
            worker = Worker(
                self._client,
                task_queue=queue,
                workflows=[JourneyStoreWorkflow],
                activities=[],
                max_concurrent_workflow_task_polls=self._max_concurrent_workflow_tasks,
                workflow_runner=self._workflow_runner,
                graceful_shutdown_timeout=timedelta(minutes=25),
            )
        else:
            worker = Worker(
                self._client,
                task_queue=queue,
                workflows=[JourneyExecutionWorkflow],
                activities=[finalize_journey_execution, resolve_and_execute_step],
                max_concurrent_activities=self._max_concurrent_activities,
                max_concurrent_workflow_task_polls=self._max_concurrent_workflow_tasks,
                workflow_runner=self._workflow_runner,
                graceful_shutdown_timeout=timedelta(minutes=25),
            )

        self._workers.append(worker)
        task = asyncio.create_task(
            self._run_worker(worker, queue),
            name=f"execution-service-worker-{queue}",
        )
        self._tasks.append(task)
        self._registered_queues.add(queue)

    async def _run_worker(self, worker: Worker, queue_name: str) -> None:
        try:
            logger.info("Execution service worker running on queue: %s", queue_name)
            await worker.run()
        except asyncio.CancelledError:
            logger.info("Execution service worker cancelled on queue: %s", queue_name)
        except Exception:
            logger.exception(
                "Execution service worker crashed on queue: %s", queue_name
            )

    async def stop(self) -> None:
        if not self._running:
            return

        logger.info("Stopping execution service workers...")
        for task in self._tasks:
            task.cancel()

        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)

        self._workers.clear()
        self._tasks.clear()
        self._registered_queues.clear()
        self._running = False
        logger.info("Execution service workers stopped")
