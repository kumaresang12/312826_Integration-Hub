"""
Embedded Temporal Worker

Runs as an asyncio background task inside the ih-server process.
Listens on per-tenant task queues and dispatches workflow / activity work.

Design notes:
- One Worker instance per tenant task queue (or a single worker on a
  shared fallback queue if you prefer).
- Worker is started during FastAPI startup_event() and stopped during shutdown.
- Uses the same Temporal client as the rest of the application.
"""

import asyncio
import logging
import os

from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.worker.workflow_sandbox import (
    SandboxedWorkflowRunner,
    SandboxRestrictions,
)

from .activities import finalize_journey_execution, resolve_and_execute_step
from .planning_workflow import PlanningWorkflow
from .workflow import JourneyExecutionWorkflow

logger = logging.getLogger(__name__)


class EmbeddedTemporalWorker:
    """
    Manages one or more Temporal workers running inside the ih-server process.

    Each worker polls on a tenant-specific task queue (ih-tasks-{tenant_id}),
    providing per-tenant isolation.  A fallback queue (ih-tasks-default) is
    always registered so workflows that don't match a specific tenant can
    still make progress.

    Usage:
        worker = EmbeddedTemporalWorker()
        await worker.start(client, tenant_ids=["ihtenant1", "ihtenant2"])
        ...
        await worker.stop()
    """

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

    async def start(
        self,
        client: Client,
        tenant_ids: list[str] | None = None,
    ) -> None:
        """
        Start Temporal workers on per-tenant task queues.

        For each tenant a dedicated worker is spun up that listens on
        ``ih-tasks-{tenant_id}``.  A fallback worker on ``ih-tasks-default``
        is always started to catch any unmatched work.

        Args:
            client: A pre-connected ``temporalio.client.Client``
            tenant_ids: Optional list of tenant IDs to register queues for.
                        If *None* or empty, only the default queue is started.
        """
        if self._running:
            logger.warning(
                "Temporal worker is already running - ignoring duplicate start()"
            )
            return

        # Execution task queues (JourneyExecutionWorkflow)
        task_queues: list[str] = []

        # Default / fallback queue
        default_queue = os.getenv("EXECUTOR_TASK_QUEUE", "ih-tasks-default")
        task_queues.append(default_queue)

        # Per-tenant execution queues
        if tenant_ids:
            for tid in tenant_ids:
                queue_name = f"ih-tasks-{tid}"
                if queue_name not in task_queues:
                    task_queues.append(queue_name)

        # Planning task queues (PlanningWorkflow)
        planning_queues: list[str] = []
        default_planning_queue = os.getenv("PLANNING_TASK_QUEUE", "ih-planning-default")
        planning_queues.append(default_planning_queue)

        if tenant_ids:
            for tid in tenant_ids:
                queue_name = f"ih-planning-{tid}"
                if queue_name not in planning_queues:
                    planning_queues.append(queue_name)

        logger.info(
            f"Starting Temporal workers on {len(task_queues)} execution queue(s): "
            f"{', '.join(task_queues)}"
        )
        logger.info(
            f"Starting Temporal workers on {len(planning_queues)} planning queue(s): "
            f"{', '.join(planning_queues)}"
        )

        # Configure workflow sandbox to pass through modules that are only used in activities
        # These modules contain I/O operations (HTTP, DB) that are not allowed in workflows
        self._workflow_runner = SandboxedWorkflowRunner(
            restrictions=SandboxRestrictions.default.with_passthrough_modules(
                # HTTP/network libraries
                "requests",
                "urllib3",
                "httplib",
                "http.client",
                "aiohttp",
                # Standard library async
                "asyncio",
                # Database libraries
                "sqlalchemy",
                "psycopg2",
                # Local executor modules (contain I/O, not used in workflows)
                "execution_service.executor",
                "execution_service.executor.models",
                "execution_service.executor.normalizer",
                "execution_service.executor.activity",
                "execution_service.executor.step_executor",
                "execution_service.executor.execution_orchestrator",
                # Temporal helper modules (used by activities/client, not by workflow)
                "execution_service.executor.temporal.stream_helper",
                "execution_service.executor.temporal.client",
                # Execution service repositories
                "execution_service.repositories",
                # Temporal client now lives in services/temporal_service
                "services.temporal_service",
                "services.temporal_service.client",
                # Repository and config modules (shared from JB)
                "repositories",
                "tenantconfig",
                "helpers.mcp_connector",
                # Pydantic models with datetime/complex defaults
                "models",
                "models.a2a_protocol",
                "models.chat_completion",
                "models.tenant_config",
                "models.agent_models",
                # Helper modules
                "helpers",
                "services",
            )
        )

        self._client = client

        for queue in task_queues:
            self._start_worker_for_queue(queue, worker_type="execution")

        for queue in planning_queues:
            self._start_worker_for_queue(queue, worker_type="planning")

        self._running = True
        logger.info("All Temporal workers started")

    def _start_worker_for_queue(
        self, queue: str, worker_type: str = "execution"
    ) -> None:
        """Spin up a single Worker + asyncio.Task for *queue* (internal, no-lock)."""
        if worker_type == "planning":
            # Planning workers only run PlanningWorkflow (no activities)
            worker = Worker(
                self._client,
                task_queue=queue,
                workflows=[PlanningWorkflow],
                activities=[],
                max_concurrent_workflow_task_polls=self._max_concurrent_workflow_tasks,
                workflow_runner=self._workflow_runner,
            )
        else:
            # Execution workers run JourneyExecutionWorkflow + activities
            worker = Worker(
                self._client,
                task_queue=queue,
                workflows=[JourneyExecutionWorkflow],
                activities=[finalize_journey_execution, resolve_and_execute_step],
                max_concurrent_activities=self._max_concurrent_activities,
                max_concurrent_workflow_task_polls=self._max_concurrent_workflow_tasks,
                workflow_runner=self._workflow_runner,
            )
        self._workers.append(worker)
        task = asyncio.create_task(
            self._run_worker(worker, queue),
            name=f"temporal-worker-{queue}",
        )
        self._tasks.append(task)
        self._registered_queues.add(queue)

    async def ensure_queue(self, tenant_id: str) -> None:
        """
        Ensure workers are polling on the task queues for *tenant_id*.

        Called dynamically when a new tenant triggers their first workflow.
        If the queues are already registered this is a no-op (O(1) set lookup).

        Args:
            tenant_id: Tenant identifier
        """
        exec_queue = f"ih-tasks-{tenant_id}"
        plan_queue = f"ih-planning-{tenant_id}"

        if not self._running or self._client is None:
            logger.warning(
                "Cannot register queues for %s: worker not running or client missing",
                tenant_id,
            )
            return

        if exec_queue not in self._registered_queues:
            logger.info(
                f"Dynamically registering execution worker for queue: {exec_queue}"
            )
            self._start_worker_for_queue(exec_queue, worker_type="execution")

        if plan_queue not in self._registered_queues:
            logger.info(
                f"Dynamically registering planning worker for queue: {plan_queue}"
            )
            self._start_worker_for_queue(plan_queue, worker_type="planning")

    async def _run_worker(self, worker: Worker, queue_name: str) -> None:
        """
        Run a single Temporal worker until cancelled.

        This is executed as a long-lived asyncio.Task.  When the FastAPI
        shutdown handler calls ``stop()``, the task is cancelled which
        triggers ``Worker.shutdown()`` through the exception handler.
        """
        try:
            logger.info(f"Temporal worker running on queue: {queue_name}")
            await worker.run()
        except asyncio.CancelledError:
            logger.info(
                f"Temporal worker on {queue_name} cancelled - shutting down gracefully"
            )
        except Exception:
            logger.exception(f"Temporal worker on {queue_name} crashed")

    async def stop(self) -> None:
        """
        Gracefully shut down all running workers.

        Called from ``app.on_event('shutdown')``.
        """
        if not self._running:
            return

        logger.info("Stopping Temporal workers...")

        # Cancel all background tasks
        for task in self._tasks:
            task.cancel()

        # Wait for tasks to finish with a timeout
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)

        self._workers.clear()
        self._tasks.clear()
        self._running = False
        logger.info("All Temporal workers stopped")
