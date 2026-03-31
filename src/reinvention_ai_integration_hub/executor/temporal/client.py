"""
Executor Temporal Client

Extends TemporalClientWrapper with all Journey Execution workflow operations.
This keeps executor-specific concerns (task queues, workflow IDs, signals,
queries) out of the shared services/temporal_service base class.
"""

import logging
import uuid
from datetime import timedelta
from typing import Any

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

    async def start_execution(
        self,
        plan_dict: dict[str, Any],
        tenant_id: str,
        execution_id: str | None = None,
        step_selection: dict[str, Any] | None = None,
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

        # Start the workflow (non-blocking)
        handle = await client.start_workflow(
            JourneyExecutionWorkflow.run,
            args=[plan_dict, tenant_id, execution_id, step_selection],
            id=workflow_id,
            task_queue=task_queue,
            # Note: search_attributes require pre-registration in Temporal namespace
            # To enable: tctl search-attribute create --name tenant_id --type Keyword
            # search_attributes={"tenant_id": [tenant_id]},
        )

        logger.info(f"Temporal workflow started: id={workflow_id}, run_id={handle.result_run_id}")

        return workflow_id

    async def query_events(self, workflow_id: str) -> list[dict[str, Any]] | None:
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
            events = await handle.query(
                JourneyExecutionWorkflow.get_events,
                rpc_timeout=timedelta(seconds=5),
            )
            return events
        except Exception as e:
            logger.warning(f"Failed to query events for {workflow_id}: {e}")
            return None  # None = query failed; [] = success but no events yet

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
            status = await handle.query(
                JourneyExecutionWorkflow.get_status,
                rpc_timeout=timedelta(seconds=5),
            )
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

    async def send_user_input(
        self,
        workflow_id: str,
        step_id: str,
        user_input: dict[str, Any],
    ) -> None:
        """
        Send a user_input_signal to a running workflow whose step is waiting for input.

        Called by JourneyBuilderService when the user's next chat message is
        the answer to the step's input prompt.

        Args:
            workflow_id: Temporal workflow ID
            step_id:     Step ID that is waiting for input
            user_input:  Dict of collected values (e.g. {"user_response": "January 2026..."})
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        payload = {"step_id": step_id, "user_input": user_input}
        logger.info(
            f"Sending user_input_signal to {workflow_id}: step={step_id}, "
            f"input_keys={list(user_input.keys())}"
        )
        await handle.signal(JourneyExecutionWorkflow.user_input_signal, payload)

    async def query_pending_input(self, workflow_id: str) -> dict[str, Any] | None:
        """
        Query whether a step is currently waiting for user input.

        Returns the pending input metadata (step_id, step_name, prompt,
        input_schema) if a step is paused, or None otherwise.

        Args:
            workflow_id: Temporal workflow ID

        Returns:
            Pending input metadata dict or None
        """
        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        try:
            return await handle.query(
                JourneyExecutionWorkflow.get_pending_input_request,
                rpc_timeout=timedelta(seconds=5),
            )
        except Exception as e:
            logger.warning(f"Failed to query pending input for {workflow_id}: {e}")
            return None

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
