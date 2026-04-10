"""
TemporalPlanningAdapter — PlanningService backed by Temporal.

Drop-in replacement for ``PlanningService`` when ``EXECUTOR_BACKEND=temporal``.
All workflow state lives in Temporal's ``PlanningWorkflow`` instead of the
in-memory ``_WORKFLOW_STORE`` dict or Postgres.

Same public interface as ``PlanningService``:
    - create_workflow(goal, tenant_id) → Workflow
    - get_workflow(workflow_id) → Workflow
    - attach_plan_and_ready(workflow_id, plan) → Workflow
    - store_execution_payload(workflow_id, payload) → Workflow
    - approve(workflow_id) → Workflow
    - reject(workflow_id) → Workflow
    - replan(workflow_id) → Workflow
    - complete(workflow_id) → Workflow
    - reject_for_replan(workflow_id, modification_notes) → Workflow
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Any, Optional

from models.planning import Plan, Workflow, WorkflowState
from models.tenant_config import TenantConfig
from services.temporal_service import get_temporal_client

logger = logging.getLogger(__name__)

# Temporal task queue for planning workflows
_PLANNING_TASK_QUEUE = os.getenv("PLANNING_TASK_QUEUE", "ih-planning-default")


class WorkflowNotFoundError(Exception):
    """Raised when a workflow_id is not found in Temporal."""


class TemporalPlanningAdapter:
    """
    PlanningService implementation backed by Temporal PlanningWorkflow.

    Each IH planning workflow maps to a long-running Temporal workflow.
    State mutations are sent as signals; state reads are Temporal queries.
    """

    def __init__(
        self,
        tenant_config: TenantConfig,
        repository=None,  # Accepted for interface compat; ignored
    ):
        self.tenant_config = tenant_config

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_client(self):
        """Get the Temporal client singleton. Raises if not connected."""
        client_wrapper = get_temporal_client()
        if client_wrapper is None or not client_wrapper.is_connected:
            raise RuntimeError(
                "Temporal client not connected — ensure EXECUTOR_BACKEND=temporal "
                "and Temporal server is running"
            )
        return client_wrapper._get_client()

    def _temporal_workflow_id(self, workflow_id: str) -> str:
        """Map a planning workflow_id to a Temporal workflow ID."""
        return f"plan-{workflow_id}"

    def _task_queue(self, tenant_id: str | None = None) -> str:
        """Per-tenant planning task queue."""
        tid = tenant_id or getattr(self.tenant_config, "tenant_id", None)
        if tid:
            return f"ih-planning-{tid}"
        return _PLANNING_TASK_QUEUE

    async def _query_state(self, workflow_id: str) -> dict[str, Any]:
        """Query PlanningWorkflow for current state dict."""
        from executor.temporal.planning_workflow import PlanningWorkflow

        client = self._get_client()
        temporal_id = self._temporal_workflow_id(workflow_id)
        handle = client.get_workflow_handle(temporal_id)
        try:
            return await handle.query(PlanningWorkflow.get_state)
        except Exception as e:
            logger.warning("Failed to query PlanningWorkflow %s: %s", temporal_id, e)
            raise WorkflowNotFoundError(workflow_id) from e

    def _dict_to_workflow(self, state_dict: dict[str, Any]) -> Workflow:
        """Reconstruct a Workflow Pydantic model from the Temporal state dict."""
        plan = state_dict.get("plan")
        if plan is not None and isinstance(plan, dict):
            plan = Plan.model_validate(plan)

        return Workflow(
            id=state_dict["id"],
            tenant_id=state_dict["tenant_id"],
            goal=state_dict["goal"],
            state=WorkflowState(state_dict["state"]),
            plan=plan,
            execution_payload=state_dict.get("execution_payload"),
            pending_questions_xml=state_dict.get("pending_questions_xml"),
            clarification_answers=state_dict.get("clarification_answers"),
            clarification_round=state_dict.get("clarification_round", 0),
            tool_call_log=state_dict.get("tool_call_log", []),
            retry_count=state_dict.get("retry_count", 0),
        )

    async def _signal(
        self, workflow_id: str, signal_name: str, payload: Any | None = None
    ) -> None:
        """Send a signal to the PlanningWorkflow."""
        from executor.temporal.planning_workflow import PlanningWorkflow

        client = self._get_client()
        temporal_id = self._temporal_workflow_id(workflow_id)
        handle = client.get_workflow_handle(temporal_id)

        signal_fn = getattr(PlanningWorkflow, signal_name, None)
        if signal_fn is None:
            raise ValueError(f"Unknown signal: {signal_name}")
        if payload is None:
            await handle.signal(signal_fn)
        else:
            await handle.signal(signal_fn, payload)

    # ------------------------------------------------------------------
    # Public interface (matches PlanningService)
    # ------------------------------------------------------------------

    async def create_workflow(self, goal: str, tenant_id: str) -> Workflow:
        """Start a new PlanningWorkflow in Temporal. Returns Workflow in THINKING state."""
        from executor.temporal.planning_workflow import PlanningWorkflow

        wf = Workflow(tenant_id=tenant_id, goal=goal)
        client = self._get_client()
        temporal_id = self._temporal_workflow_id(wf.id)
        task_queue = self._task_queue(tenant_id)

        await client.start_workflow(
            PlanningWorkflow.run,
            args=[wf.id, tenant_id, goal],
            id=temporal_id,
            task_queue=task_queue,
        )

        logger.info(
            "[TEMPORAL_PLANNING] Started PlanningWorkflow %s (temporal_id=%s, queue=%s)",
            wf.id,
            temporal_id,
            task_queue,
        )
        return wf

    async def get_workflow(self, workflow_id: str) -> Workflow:
        """Query PlanningWorkflow for current state. Raises WorkflowNotFoundError."""
        state_dict = await self._query_state(workflow_id)
        return self._dict_to_workflow(state_dict)

    async def attach_plan_and_ready(
        self, workflow_id: str, plan: Plan | None = None
    ) -> Workflow:
        """Signal PlanningWorkflow: attach plan + transition THINKING → PLAN_READY."""
        plan_dict = plan.model_dump(mode="json") if plan else None
        # Get current execution_payload (may have been stored separately)
        state = await self._query_state(workflow_id)
        current_payload = state.get("execution_payload")

        await self._signal(
            workflow_id,
            "attach_plan",
            {"plan": plan_dict, "execution_payload": current_payload},
        )
        logger.info("[TEMPORAL_PLANNING] Workflow %s → PLAN_READY", workflow_id)
        return await self.get_workflow(workflow_id)

    async def store_execution_payload(
        self, workflow_id: str, payload: dict
    ) -> Workflow:
        """Signal PlanningWorkflow: store execution_payload."""
        await self._signal(workflow_id, "store_payload", payload)
        logger.info(
            "[TEMPORAL_PLANNING] Stored execution_payload for %s (%d matches)",
            workflow_id,
            len(payload.get("matches", [])),
        )
        return await self.get_workflow(workflow_id)

    async def approve(self, workflow_id: str) -> Workflow:
        """Signal PlanningWorkflow: PLAN_READY → APPROVED."""
        await self._signal(workflow_id, "approve")
        logger.info("[TEMPORAL_PLANNING] Workflow %s → APPROVED", workflow_id)
        return await self.get_workflow(workflow_id)

    async def reject(self, workflow_id: str) -> Workflow:
        """Signal PlanningWorkflow: PLAN_READY → THINKING."""
        await self._signal(workflow_id, "reject")
        logger.info(
            "[TEMPORAL_PLANNING] Workflow %s → THINKING (rejected)", workflow_id
        )
        return await self.get_workflow(workflow_id)

    async def reject_for_replan(
        self, workflow_id: str, modification_notes: str = ""
    ) -> Workflow:
        """Signal reject + store modification notes."""
        if modification_notes:
            state = await self._query_state(workflow_id)
            existing = state.get("clarification_answers") or ""
            separator = "\n\n" if existing else ""
            enriched = (
                existing
                + separator
                + f"User modification request: {modification_notes}"
            )
            await self._signal(
                workflow_id,
                "update_thinking_state",
                {"clarification_answers": enriched, "pending_questions_xml": None},
            )

        await self._signal(workflow_id, "reject")
        logger.info("[TEMPORAL_PLANNING] Workflow %s rejected for replan", workflow_id)
        return await self.get_workflow(workflow_id)

    async def replan(self, workflow_id: str) -> Workflow:
        """Transition back to THINKING (valid from PLAN_READY or APPROVED)."""
        wf = await self.get_workflow(workflow_id)
        if wf.state == WorkflowState.PLAN_READY:
            return await self.reject(workflow_id)
        elif wf.state == WorkflowState.APPROVED:
            # For APPROVED → THINKING, signal reject (planning workflow treats it the same)
            await self._signal(workflow_id, "reject")
            return await self.get_workflow(workflow_id)
        else:
            raise RuntimeError(
                f"Cannot replan workflow {workflow_id} in state {wf.state}"
            )

    async def complete(self, workflow_id: str) -> Workflow:
        """Signal PlanningWorkflow: APPROVED → COMPLETE."""
        await self._signal(workflow_id, "complete")
        logger.info("[TEMPORAL_PLANNING] Workflow %s → COMPLETE", workflow_id)
        return await self.get_workflow(workflow_id)

    def pause(self, workflow_id: str) -> Workflow:
        """Not supported in Temporal planning mode — raise."""
        raise NotImplementedError("pause() not supported in Temporal planning mode")

    def resume(self, workflow_id: str) -> Workflow:
        """Not supported in Temporal planning mode — raise."""
        raise NotImplementedError("resume() not supported in Temporal planning mode")
