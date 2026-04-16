"""
Temporal PlanningWorkflow — long-running workflow that holds planning state.

This workflow replaces the in-memory ``_WORKFLOW_STORE`` dict and
Postgres ``workflows`` table when ``EXECUTOR_BACKEND=temporal``.

Lifecycle:
    1. Started when the user's first chat message triggers plan creation.
    2. Holds ``plan``, ``execution_payload``, and ``state`` as durable state.
    3. Receives signals from the HTTP layer for state transitions
       (attach_plan, approve, reject, complete).
    4. On approval, spawns ``JourneyExecutionWorkflow`` as a child workflow.
    5. Forwards child workflow events for SSE streaming.
    6. Completes when the user's session times out or the workflow is
       explicitly marked complete.

Query handlers expose the current state so any container instance can
reconstruct the ``Workflow`` Pydantic model for the HTTP layer.
"""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from typing import Any

from temporalio import workflow

# Workflow-safe imports via passthrough
with workflow.unsafe.imports_passed_through():
    from execution_service.executor.temporal.workflow import JourneyExecutionWorkflow

# Planning workflow timeout (how long to wait for user to approve/interact)
_PLANNING_TIMEOUT_HOURS = int(os.getenv("PLANNING_WORKFLOW_TIMEOUT_HOURS", "24"))


@workflow.defn
class PlanningWorkflow:
    """
    Durable planning workflow that holds workflow state across containers.

    State is queryable from any container via Temporal's query mechanism,
    eliminating the need for in-memory dicts or database persistence.
    """

    def __init__(self) -> None:
        self._workflow_id: str = ""
        self._tenant_id: str = ""
        self._goal: str = ""
        self._state: str = "THINKING"
        self._plan: dict[str, Any] | None = None
        self._execution_payload: dict[str, Any] | None = None
        self._pending_questions_xml: str | None = None
        self._clarification_answers: str | None = None
        self._clarification_round: int = 0
        self._tool_call_log: list[dict[str, Any]] = []
        self._retry_count: int = 0
        self._created_at: str = ""
        self._updated_at: str = ""

        # Execution child workflow state
        self._child_workflow_id: str | None = None
        self._child_events: list[dict[str, Any]] = []
        self._child_status: dict[str, Any] = {}

        # Completion signal
        self._completed = False

    # ------------------------------------------------------------------
    # Main workflow run
    # ------------------------------------------------------------------

    @workflow.run
    async def run(
        self,
        workflow_id: str,
        tenant_id: str,
        goal: str,
    ) -> dict[str, Any]:
        """
        Main entry point. Waits for signals until completed or timed out.

        Args:
            workflow_id: Planning workflow ID (``wf-xxxx``)
            tenant_id: Tenant identifier
            goal: User's natural-language goal
        """
        self._workflow_id = workflow_id
        self._tenant_id = tenant_id
        self._goal = goal
        now = workflow.now().isoformat()
        self._created_at = now
        self._updated_at = now

        workflow.logger.info(
            "PlanningWorkflow started: id=%s, tenant=%s", workflow_id, tenant_id
        )

        # Wait until explicitly completed or timeout
        try:
            await workflow.wait_condition(
                lambda: self._completed,
                timeout=timedelta(hours=_PLANNING_TIMEOUT_HOURS),
            )
        except asyncio.TimeoutError:
            workflow.logger.warning(
                "PlanningWorkflow %s timed out after %d hours",
                workflow_id,
                _PLANNING_TIMEOUT_HOURS,
            )

        return self._get_state_dict()

    # ------------------------------------------------------------------
    # Signal handlers
    # ------------------------------------------------------------------

    @workflow.signal
    async def attach_plan(
        self,
        payload: dict[str, Any],
    ) -> None:
        """
        Attach plan and execution_payload, transition THINKING → PLAN_READY.

        Temporal Python signals support a single payload argument, so both
        fields are wrapped into one dict.
        """
        if self._state != "THINKING":
            workflow.logger.warning(
                "attach_plan ignored: workflow %s in state %s (expected THINKING)",
                self._workflow_id,
                self._state,
            )
            return

        plan = payload.get("plan")
        execution_payload = payload.get("execution_payload")
        self._plan = plan
        if execution_payload is not None:
            self._execution_payload = execution_payload
        self._state = "PLAN_READY"
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info(
            "PlanningWorkflow %s → PLAN_READY (%d matches)",
            self._workflow_id,
            len((execution_payload or {}).get("matches", [])),
        )

    @workflow.signal
    async def store_payload(self, execution_payload: dict[str, Any]) -> None:
        """Store or update the execution_payload without changing state."""
        self._execution_payload = execution_payload
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info(
            "PlanningWorkflow %s: stored execution_payload (%d matches)",
            self._workflow_id,
            len(execution_payload.get("matches", [])),
        )

    @workflow.signal
    async def approve(self) -> None:
        """Transition PLAN_READY → APPROVED."""
        if self._state != "PLAN_READY":
            workflow.logger.warning(
                "approve ignored: workflow %s in state %s (expected PLAN_READY)",
                self._workflow_id,
                self._state,
            )
            return

        self._state = "APPROVED"
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("PlanningWorkflow %s → APPROVED", self._workflow_id)

    @workflow.signal
    async def reject(self) -> None:
        """Transition PLAN_READY → THINKING (replan)."""
        if self._state != "PLAN_READY":
            workflow.logger.warning(
                "reject ignored: workflow %s in state %s (expected PLAN_READY)",
                self._workflow_id,
                self._state,
            )
            return

        self._state = "THINKING"
        self._plan = None
        self._execution_payload = None
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info(
            "PlanningWorkflow %s → THINKING (rejected for replan)", self._workflow_id
        )

    @workflow.signal
    async def complete(self) -> None:
        """Transition APPROVED → COMPLETE and finish the planning workflow."""
        if self._state not in ("APPROVED", "COMPLETE"):
            workflow.logger.warning(
                "complete ignored: workflow %s in state %s",
                self._workflow_id,
                self._state,
            )
            return

        self._state = "COMPLETE"
        self._updated_at = workflow.now().isoformat()
        self._completed = True
        workflow.logger.info("PlanningWorkflow %s → COMPLETE", self._workflow_id)

    @workflow.signal
    async def update_thinking_state(self, updates: dict[str, Any]) -> None:
        """
        Update mutable fields during the THINKING phase (questions, answers, etc.).

        Accepted keys: pending_questions_xml, clarification_answers,
        clarification_round, tool_call_log, retry_count.
        """
        if "pending_questions_xml" in updates:
            self._pending_questions_xml = updates["pending_questions_xml"]
        if "clarification_answers" in updates:
            self._clarification_answers = updates["clarification_answers"]
        if "clarification_round" in updates:
            self._clarification_round = updates["clarification_round"]
        if "tool_call_log" in updates:
            self._tool_call_log = updates["tool_call_log"]
        if "retry_count" in updates:
            self._retry_count = updates["retry_count"]
        self._updated_at = workflow.now().isoformat()

    # ------------------------------------------------------------------
    # Query handlers
    # ------------------------------------------------------------------

    @workflow.query
    def get_state(self) -> dict[str, Any]:
        """Return the full planning workflow state as a serialisable dict."""
        return self._get_state_dict()

    @workflow.query
    def get_execution_payload(self) -> dict[str, Any] | None:
        """Return just the execution_payload (for the execute endpoint)."""
        return self._execution_payload

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_state_dict(self) -> dict[str, Any]:
        """Build a dict matching the Workflow Pydantic model fields."""
        return {
            "id": self._workflow_id,
            "tenant_id": self._tenant_id,
            "goal": self._goal,
            "state": self._state,
            "plan": self._plan,
            "execution_payload": self._execution_payload,
            "pending_questions_xml": self._pending_questions_xml,
            "clarification_answers": self._clarification_answers,
            "clarification_round": self._clarification_round,
            "tool_call_log": self._tool_call_log,
            "retry_count": self._retry_count,
            "created_at": self._created_at,
            "updated_at": self._updated_at,
        }
