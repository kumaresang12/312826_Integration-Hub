"""
Executor Temporal Client

Extends TemporalClientWrapper with all Journey Execution workflow operations.
This keeps executor-specific concerns (task queues, workflow IDs, signals,
queries) out of the shared services/temporal_service base class.
"""

import logging
import uuid
from typing import Any

from temporalio.common import WorkflowIDConflictPolicy

from services.temporal_service.client import TemporalClientWrapper

from .workflow import JourneyExecutionWorkflow

logger = logging.getLogger(__name__)


class ExecutorTemporalClient(TemporalClientWrapper):
    """
    Executor-specific Temporal client.

    Adds methods for starting and interacting with JourneyExecutionWorkflow
    on top of the generic connection management in TemporalClientWrapper.
    """

    def _get_task_queue(self, tenant_id: str) -> str:
        """
        Generate a per-tenant task queue name.

        This provides tenant isolation: each tenant's workflows run on
        a dedicated task queue, allowing independent scaling and routing.

        Args:
            tenant_id: Tenant identifier

        Returns:
            Task queue name (e.g., "ih-tasks-ihtenant1")
        """
        return f"ih-tasks-{tenant_id}"

    def _get_workflow_id(self, tenant_id: str, execution_id: str) -> str:
        """
        Generate an idempotent workflow ID.

        Format: journey-{tenant_id}-{execution_id}
        This prevents duplicate executions for the same request.

        Args:
            tenant_id: Tenant identifier
            execution_id: Execution identifier

        Returns:
            Workflow ID string
        """
        return f"journey-{tenant_id}-{execution_id}"

    def get_workflow_id(self, tenant_id: str, execution_id: str) -> str:
        """Public accessor for the deterministic workflow ID."""
        return self._get_workflow_id(tenant_id, execution_id)

    async def check_existing_execution(self, tenant_id: str, execution_id: str) -> dict[str, Any] | None:
        """
        Check whether a Temporal workflow already exists for this execution.

        Used by TemporalExecutionStreamHelper to detect SSE-reconnect scenarios.
        Returns a status dict with ``workflow_id`` key on three possible paths:

        - RUNNING   → {"workflow_id": ..., "status": "running", ...live query data}
                      stream_helper will reconnect + live-poll.
        - COMPLETED → {"workflow_id": ..., "status": "success"|"failed", "events": [...], ...}
                      stream_helper will replay stored events as a burst and close.
        - not found → None — stream_helper starts a fresh execution.

        Args:
            tenant_id: Tenant identifier
            execution_id: Stable execution identifier (e.g. derived from Canvas wf_id)

        Returns:
            Status dict (including ``workflow_id`` key) if the workflow exists,
            or ``None`` if it has never been started.
        """
        workflow_id = self._get_workflow_id(tenant_id, execution_id)
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)

        # Step 1: describe() works for both running AND completed workflows within
        # the Temporal namespace retention window.  Use it to branch without making
        # a query call (which only works on RUNNING workflows).
        try:
            desc = await handle.describe()
            status_name = desc.status.name  # "RUNNING", "COMPLETED", "FAILED", etc.
        except Exception as exc:
            logger.debug(
                f"check_existing_execution: no existing workflow {workflow_id}: {exc}"
            )
            return None

        if status_name == "RUNNING":
            # Live reconnect: query for current status (includes HITL state)
            try:
                status = await self.query_status(workflow_id)
                logger.info(
                    f"check_existing_execution: found RUNNING workflow {workflow_id}"
                )
                return {"workflow_id": workflow_id, **status}
            except Exception as exc:
                logger.warning(
                    f"check_existing_execution: failed to query RUNNING workflow {workflow_id}: {exc}"
                )
                return None

        if status_name == "COMPLETED":
            # History replay: workflow finished — retrieve its return value from
            # Temporal's DB.  execution_result now includes "events" (Change 1).
            # This only works because we return instead of raise for failed journeys
            # (Change 2); Temporal marks those as COMPLETED, not FAILED.
            try:
                result = await handle.result()
                logger.info(
                    f"check_existing_execution: found COMPLETED workflow {workflow_id}, "
                    f"status={result.get('status')}, events={len(result.get('events', []))}"
                )
                return {
                    "workflow_id": workflow_id,
                    "status": result.get("status", "success"),  # "success" or "failed"
                    "events": result.get("events", []),
                    "steps_completed": result.get("steps_completed", 0),
                    "steps_failed": result.get("steps_failed", 0),
                    "steps_skipped": result.get("steps_skipped", 0),
                    "total_steps": result.get("total_steps", 0),
                    # Stored so stream_helper can compare against the incoming
                    # step_selection to decide replay vs. fresh execution.
                    "stored_step_selection": (result.get("metadata") or {}).get("initial_step_selection"),
                    # Cumulative completed step IDs across all partial runs.
                    "cumulative_completed_ids": (result.get("metadata") or {}).get("cumulative_completed_ids") or [],
                }
            except Exception as exc:
                logger.warning(
                    f"check_existing_execution: failed to fetch result for {workflow_id}: {exc}"
                )
                return None

        # FAILED (actual crash), CANCELED, TIMED_OUT, etc. — don't replay, allow fresh run
        logger.debug(
            f"check_existing_execution: workflow {workflow_id} is {status_name}, skipping"
        )
        return None

    async def start_execution(
        self,
        plan_dict: dict[str, Any],
        tenant_id: str,
        execution_id: str | None = None,
        step_selection: dict[str, Any] | None = None,
        prior_completed_ids: list[str] | None = None,
    ) -> str:
        """
        Start a journey execution workflow on Temporal.

        Args:
            plan_dict: Serialized NormalizedPlan as dict
            tenant_id: Tenant ID for isolation
            execution_id: Optional execution ID (generated if not provided)
            step_selection: Optional inline selection filter from the execution
                command (e.g. {"phases": ["Phase 2"], "step_ids": []}).
                None or empty → run all steps.

        Returns:
            Workflow ID of the started workflow
        """
        client = self._get_client()
        execution_id = execution_id or f"exec-{uuid.uuid4().hex[:12]}"
        workflow_id = self._get_workflow_id(tenant_id, execution_id)
        task_queue = self._get_task_queue(tenant_id)

        logger.info(
            f"Starting Temporal workflow: id={workflow_id}, "
            f"task_queue={task_queue}, steps={len(plan_dict.get('steps', []))}, "
            f"step_selection={step_selection}"
        )

        # Start the workflow (non-blocking).
        # USE_EXISTING: if this workflow ID is already RUNNING, return a handle
        # to the existing run instead of raising WorkflowAlreadyStartedError.
        # This is the safe reconnect path — no duplicate execution is spawned.
        handle = await client.start_workflow(
            JourneyExecutionWorkflow.run,
            args=[plan_dict, tenant_id, execution_id, step_selection, prior_completed_ids],
            id=workflow_id,
            task_queue=task_queue,
            id_conflict_policy=WorkflowIDConflictPolicy.USE_EXISTING,
            # Note: search_attributes require pre-registration in Temporal namespace
            # To enable: tctl search-attribute create --name tenant_id --type Keyword
            # search_attributes={"tenant_id": [tenant_id]},
        )

        logger.info(f"Temporal workflow started: id={workflow_id}, run_id={handle.result_run_id}")

        return workflow_id

    async def query_events(self, workflow_id: str) -> list[dict[str, Any]]:
        """
        Query workflow for accumulated step events.

        Used by the SSE stream helper to poll for new events.

        Args:
            workflow_id: Temporal workflow ID

        Returns:
            List of event dicts
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)

        try:
            events = await handle.query(JourneyExecutionWorkflow.get_events)
            return events
        except Exception as e:
            logger.warning(f"Failed to query events for {workflow_id}: {e}")
            return []

    async def query_status(self, workflow_id: str) -> dict[str, Any]:
        """
        Query workflow for current execution status.

        Used by the SSE stream helper to detect completion.

        Args:
            workflow_id: Temporal workflow ID

        Returns:
            Status dict with status, current_step, counts
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)

        try:
            status = await handle.query(JourneyExecutionWorkflow.get_status)
            return status
        except Exception as e:
            logger.warning(f"Failed to query status for {workflow_id}: {e}")
            return {"status": "unknown", "error": str(e)}

    async def execute_update_live_state(self, workflow_id: str) -> dict[str, Any]:
        """
        Fetch a strongly-consistent mid-execution snapshot via Temporal Update.

        Unlike query_events / query_status which are served from a potentially
        stale worker-side cache, Update handlers run inside the workflow event
        loop and are guaranteed to reflect the latest workflow state.

        Use this from the Canvas UI (or any on-demand read) when you need a
        fresh snapshot without waiting for the workflow to complete.

        Args:
            workflow_id: Temporal workflow ID

        Returns:
            Live-state dict: status, counts (completed/failed/skipped/total),
            abort_flag, and the full events list up to this moment.
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)

        try:
            result = await handle.execute_update(JourneyExecutionWorkflow.get_live_state)
            return result
        except Exception as e:
            logger.warning(f"Failed to execute update get_live_state for {workflow_id}: {e}")
            return {"status": "unknown", "error": str(e)}

    async def send_step_selection(
        self,
        workflow_id: str,
        phases: list[str] | None = None,
        step_ids: list[str] | None = None,
    ) -> None:
        """
        Send a step_selection_signal to a running workflow.

        Called by the intent detector when the user restricts execution to
        specific phases or steps (e.g. "run only Phase 1").

        Args:
            workflow_id: Temporal workflow ID
            phases:      Phase names to include (e.g. ["Phase 1", "Phase 2"])
            step_ids:    Explicit step IDs to include (e.g. ["Step: 2", "Step: 4"])
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        payload = {"phases": phases or [], "step_ids": step_ids or []}
        logger.info(f"Sending step_selection_signal to {workflow_id}: {payload}")
        await handle.signal(JourneyExecutionWorkflow.step_selection_signal, payload)

    async def send_step_approval(
        self,
        workflow_id: str,
        step_id: str,
        decision: str,
        approved_by: str | None = None,
        comment: str | None = None,
    ) -> None:
        """
        Send a step_approval_signal to a running workflow.

        Called by the intent detector when the user approves or rejects a
        paused step (e.g. "approved" / "looks good" / "reject").

        Args:
            workflow_id:  Temporal workflow ID
            step_id:      Step ID that is awaiting approval
            decision:     "approved" or "rejected"
            approved_by:  Optional approver identifier
            comment:      Optional reviewer comment
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        payload = {
            "step_id": step_id,
            "decision": decision,
            "approved_by": approved_by,
            "comment": comment,
        }
        logger.info(
            f"Sending step_approval_signal to {workflow_id}: step={step_id}, decision={decision}"
        )
        await handle.signal(JourneyExecutionWorkflow.step_approval_signal, payload)

    async def pause_execution(self, workflow_id: str) -> None:
        """Send pause_signal to a running workflow."""
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        logger.info(f"Sending pause_signal to {workflow_id}")
        await handle.signal(JourneyExecutionWorkflow.pause_signal)

    async def resume_execution(self, workflow_id: str) -> None:
        """Send resume_signal to a paused workflow."""
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        logger.info(f"Sending resume_signal to {workflow_id}")
        await handle.signal(JourneyExecutionWorkflow.resume_signal)

    async def get_result(self, workflow_id: str) -> dict[str, Any]:
        """
        Wait for and return the final workflow result.

        Blocks until the workflow completes.

        Args:
            workflow_id: Temporal workflow ID

        Returns:
            Serialized ExecutionResult as dict
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        return await handle.result()
