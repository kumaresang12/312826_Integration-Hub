"""
Execution Service Temporal Client
==================================

Extends TemporalClientWrapper with journey store and execution workflow operations.
Uses the ``execution`` namespace for clean isolation from JB planning workflows.
"""

import logging
import uuid
from typing import Any

from services.temporal_service.client import TemporalClientWrapper

from execution_service.core.journey_store_workflow import JourneyStoreWorkflow
from execution_service.executor.normalizer import _coerce_depends_on

logger = logging.getLogger(__name__)

# Execution service uses a dedicated Temporal namespace
EXECUTION_NAMESPACE = "default"
JOURNEY_STORE_TASK_QUEUE = "execution-journey-store"
EXECUTION_TASK_QUEUE_PREFIX = "execution-tasks"


class ExecutionServiceTemporalClient(TemporalClientWrapper):
    """
    Temporal client for the Execution Service.

    Provides methods for:
    - Journey store workflows (create, update, query, cancel)
    - Execution workflow lifecycle (start, query events/status, signals)
    """

    def _journey_workflow_id(self, tenant_id: str, journey_id: str) -> str:
        return f"journey-{tenant_id}-{journey_id}"

    def _execution_workflow_id(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> str:
        return f"exec-{tenant_id}-{journey_id}"

    def _execution_task_queue(self, tenant_id: str) -> str:
        return f"{EXECUTION_TASK_QUEUE_PREFIX}-{tenant_id}"

    @staticmethod
    def _normalize_journey_payload(payload: dict[str, Any]) -> dict[str, Any]:
        """
        Canonicalize stored journey payload shape.

        Ensures payload is in phases format for consistency.
        """
        if not isinstance(payload, dict):
            return payload

        # Store as-is if already in phases format
        if "phases" in payload:
            return payload

        return payload

    # ── Journey Store Operations ──────────────────────────────────────

    async def create_journey(
        self,
        tenant_id: str,
        payload: dict[str, Any],
        journey_id: str | None = None,
    ) -> str:
        """
        Start a JourneyStoreWorkflow to persist the journey payload.

        Returns the journey_id.
        """
        client = self._get_client()
        journey_id = journey_id or f"j-{uuid.uuid4().hex[:12]}"
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        normalized_payload = self._normalize_journey_payload(payload)

        logger.info(f"Creating journey store workflow: {workflow_id}")

        await client.start_workflow(
            JourneyStoreWorkflow.run,
            args=[tenant_id, journey_id, normalized_payload],
            id=workflow_id,
            task_queue=JOURNEY_STORE_TASK_QUEUE,
        )

        logger.info(f"Journey store workflow started: {workflow_id}")
        return journey_id

    async def update_journey_payload(
        self,
        tenant_id: str,
        journey_id: str,
        payload: dict[str, Any],
    ) -> None:
        """Signal the journey store workflow to update the payload."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        normalized_payload = self._normalize_journey_payload(payload)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.update_payload, normalized_payload)
        logger.info(f"Journey payload updated: {workflow_id}")

    async def get_journey_state(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> dict[str, Any]:
        """Query the journey store workflow for current state."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        try:
            return await handle.query(JourneyStoreWorkflow.get_state)
        except Exception as e:
            logger.warning(f"Failed to query state for {workflow_id}: {e}")
            raise

    async def get_journey_payload(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> dict[str, Any]:
        """Query the journey store workflow for the stored payload."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        try:
            return await handle.query(JourneyStoreWorkflow.get_payload)
        except Exception as e:
            logger.warning(f"Failed to query payload for {workflow_id}: {e}")
            raise

    async def cancel_journey(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> None:
        """Signal the journey store workflow to cancel, then cancel execution if running."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)

        # Get current state to find linked execution workflow
        try:
            state = await handle.query(JourneyStoreWorkflow.get_state)
            exec_wf_id = state.get("execution_workflow_id")
        except Exception:
            exec_wf_id = None

        # Cancel the store workflow
        await handle.signal(JourneyStoreWorkflow.cancel)
        logger.info(f"Journey cancelled: {workflow_id}")

        # Also cancel the execution workflow if one is linked
        if exec_wf_id:
            try:
                exec_handle = client.get_workflow_handle(exec_wf_id)
                await exec_handle.cancel()
                logger.info(f"Execution workflow cancelled: {exec_wf_id}")
            except Exception as e:
                logger.warning(f"Failed to cancel execution workflow {exec_wf_id}: {e}")

    async def get_step_result(
        self,
        tenant_id: str,
        journey_id: str,
        step_id: str,
    ) -> dict[str, Any] | None:
        """Query step results — tries execution workflow first, falls back to store."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()

        # Try execution workflow first (has live results during/after execution)
        exec_workflow_id = self._execution_workflow_id(tenant_id, journey_id)
        try:
            handle = client.get_workflow_handle(exec_workflow_id)
            all_results = await handle.query(JourneyExecutionWorkflow.get_step_results)
            result = all_results.get(step_id)
            if result is not None:
                return result
        except Exception as e:
            logger.debug(
                f"Execution workflow query failed for {exec_workflow_id}/{step_id}: {e}"
            )

        # Fall back to store workflow (has synced results after completion)
        store_workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        try:
            handle = client.get_workflow_handle(store_workflow_id)
            all_results = await handle.query(JourneyStoreWorkflow.get_step_result)
            return all_results.get(step_id)
        except Exception as e:
            logger.warning(
                f"Failed to query step result for {store_workflow_id}/{step_id}: {e}"
            )
            raise

    async def get_all_step_results(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> dict[str, dict[str, Any]]:
        """Return all step results for a journey (execution wf first, falls back to store)."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()

        exec_workflow_id = self._execution_workflow_id(tenant_id, journey_id)
        try:
            handle = client.get_workflow_handle(exec_workflow_id)
            results = await handle.query(JourneyExecutionWorkflow.get_step_results)
            if results:
                return results
        except Exception as e:
            logger.debug(f"Execution workflow step-results query failed for {exec_workflow_id}: {e}")

        store_workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        try:
            handle = client.get_workflow_handle(store_workflow_id)
            return await handle.query(JourneyStoreWorkflow.get_step_result)
        except Exception as e:
            logger.warning(f"Failed to query all step results for {store_workflow_id}: {e}")
            return {}

    # ── Execution Workflow Operations ─────────────────────────────────

    async def start_execution(
        self,
        tenant_id: str,
        journey_id: str,
        plan_dict: dict[str, Any],
        step_selection: dict[str, Any] | None = None,
        presigned_url: str | None = None,
    ) -> str:
        """
        Start the execution workflow for a journey.

        Links the execution workflow to the journey store workflow.
        Returns the execution workflow ID.
        """
        # Import here to avoid circular imports (workflow references activities)
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )
        from temporalio.common import (
            WorkflowIDConflictPolicy,
            WorkflowIDReusePolicy,
        )

        client = self._get_client()
        execution_id = f"exec-{uuid.uuid4().hex[:12]}"
        exec_workflow_id = self._execution_workflow_id(tenant_id, journey_id)
        task_queue = self._execution_task_queue(tenant_id)

        logger.info(
            f"Starting execution workflow: id={exec_workflow_id}, "
            f"task_queue={task_queue}, steps={len(plan_dict.get('steps', []))}"
        )

        await client.start_workflow(
            JourneyExecutionWorkflow.run,
            args=[plan_dict, tenant_id, execution_id, step_selection, presigned_url],
            id=exec_workflow_id,
            task_queue=task_queue,
            id_reuse_policy=WorkflowIDReusePolicy.ALLOW_DUPLICATE,
            id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
        )

        # Link execution to the store workflow
        store_workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        try:
            store_handle = client.get_workflow_handle(store_workflow_id)
            await store_handle.signal(
                JourneyStoreWorkflow.set_execution_workflow_id,
                exec_workflow_id,
            )
        except Exception as e:
            logger.warning(f"Failed to link execution to store: {e}")

        logger.info(f"Execution workflow started: {exec_workflow_id}")
        return exec_workflow_id

    async def query_execution_events(self, workflow_id: str) -> list[dict[str, Any]]:
        """Query execution workflow for accumulated step events."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        try:
            return await handle.query(JourneyExecutionWorkflow.get_events)
        except Exception as e:
            logger.warning(f"Failed to query events for {workflow_id}: {e}")
            return []

    async def query_execution_status(self, workflow_id: str) -> dict[str, Any]:
        """Query execution workflow for current status."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        try:
            return await handle.query(JourneyExecutionWorkflow.get_status)
        except Exception as e:
            logger.warning(f"Failed to query status for {workflow_id}: {e}")
            return {"status": "unknown", "error": str(e)}

    async def send_step_approval(
        self,
        workflow_id: str,
        step_id: str,
        decision: str,
        comment: str | None = None,
    ) -> None:
        """Send approval signal to execution workflow."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        payload = {
            "step_id": step_id,
            "decision": decision,
            "comment": comment,
        }
        await handle.signal(JourneyExecutionWorkflow.step_approval_signal, payload)

    async def send_hitl_tool_response(
        self,
        workflow_id: str,
        payload: dict[str, Any],
    ) -> None:
        """Send HITL tool response signal to execution workflow."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyExecutionWorkflow.hitl_tool_response_signal, payload)

    # ── Planning Signals (called via HTTP planning routes) ────────────

    async def attach_plan(
        self,
        tenant_id: str,
        journey_id: str,
        data: dict[str, Any],
    ) -> None:
        """Signal JourneyStoreWorkflow to attach plan + payload → PLAN_READY.

        Converts execution_payload to phases format before storage so Temporal
        always holds phases format regardless of the agent-matching service output.
        """
        # Convert matches → phases if the execution_payload is in matches format
        if "execution_payload" in data:
            ep = data["execution_payload"]
            if isinstance(ep, dict) and "matches" in ep and "phases" not in ep:
                data = {
                    **data,
                    "execution_payload": self._matches_to_phases(ep),
                }

        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.attach_plan, data)
        logger.info(f"Plan attached for journey: {workflow_id}")

    @staticmethod
    def _matches_to_phases(payload: dict[str, Any]) -> dict[str, Any]:
        """Convert agent-matching output (matches format) to phases format."""
        phases = []
        for m in payload.get("matches", []):
            phases.append(
                {
                    "stepNumber": m.get("stepNumber", ""),
                    "step_name": m.get("step_name", m.get("stepName", "Unnamed Step")),
                    "step_description": m.get(
                        "step_description", m.get("description", "")
                    ),
                    "phase": m.get("phase", ""),
                    "sub_phase": m.get("SubPhase") or m.get("sub_phase", ""),
                    "primaryAgent": m.get("primaryAgent")
                    or m.get("agentMetadata")
                    or {},
                    "primaryScore": m.get("primaryScore", 0),
                    "secondaryAgents": m.get("secondaryAgents", []),
                    "skills": m.get("skills", []),
                    "justification": m.get("justification", ""),
                    "dependsOn": _coerce_depends_on(
                        m.get("dependsOn") or m.get("Pre-Requisite")
                    ),
                    "isParallelizable": m.get("isParallelizable", False),
                    "toolMetadata": m.get("toolMetadata") or {},
                }
            )
        return {"phases": phases}

    async def approve_plan(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> None:
        """Signal JourneyStoreWorkflow to approve plan → APPROVED."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.approve_plan)
        logger.info(f"Plan approved for journey: {workflow_id}")

    async def reject_plan(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> None:
        """Signal JourneyStoreWorkflow to reject plan → THINKING."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.reject_plan)
        logger.info(f"Plan rejected for journey: {workflow_id}")

    async def reject_for_replan(
        self,
        tenant_id: str,
        journey_id: str,
        updates: dict[str, Any],
    ) -> None:
        """Signal JourneyStoreWorkflow to reject plan with notes → THINKING."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.reject_for_replan, updates)
        logger.info(f"Plan rejected for replan for journey: {workflow_id}")

    async def update_thinking_state(
        self,
        tenant_id: str,
        journey_id: str,
        updates: dict[str, Any],
    ) -> None:
        """Signal JourneyStoreWorkflow to update clarification metadata."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.update_thinking_state, updates)
        logger.info(f"Thinking state updated for journey: {workflow_id}")

    async def sync_execution_state(
        self,
        tenant_id: str,
        journey_id: str,
        state: dict[str, Any],
    ) -> None:
        """Signal JourneyStoreWorkflow with execution progress/final state."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.update_execution_state, state)
        logger.info(f"Synced execution state to store: {workflow_id} -> {state}")

    async def query_execution_step_results(
        self, workflow_id: str
    ) -> dict[str, dict[str, Any]]:
        """Query execution workflow for all step result dicts."""
        from execution_service.executor.temporal.workflow import (
            JourneyExecutionWorkflow,
        )

        client = self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        try:
            return await handle.query(JourneyExecutionWorkflow.get_step_results)
        except Exception as e:
            logger.warning(f"Failed to query step results for {workflow_id}: {e}")
            return {}

    async def sync_step_results(
        self,
        tenant_id: str,
        journey_id: str,
        step_results: dict[str, dict[str, Any]],
    ) -> None:
        """Signal JourneyStoreWorkflow with each step result."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        for step_id, result in step_results.items():
            result_with_id = {"step_id": step_id, **result}
            await handle.signal(JourneyStoreWorkflow.report_step_result, result_with_id)
        logger.info(f"Synced {len(step_results)} step results to store: {workflow_id}")

    async def complete_planning(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> None:
        """Signal JourneyStoreWorkflow to mark planning as COMPLETE."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.complete_planning)
        logger.info(f"Planning completed for journey: {workflow_id}")

    async def revert_to_approved(
        self,
        tenant_id: str,
        journey_id: str,
    ) -> None:
        """Signal JourneyStoreWorkflow to revert to APPROVED after partial/failed execution."""
        client = self._get_client()
        workflow_id = self._journey_workflow_id(tenant_id, journey_id)
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(JourneyStoreWorkflow.revert_to_approved)
        logger.info(f"Reverted to APPROVED for journey: {workflow_id}")
