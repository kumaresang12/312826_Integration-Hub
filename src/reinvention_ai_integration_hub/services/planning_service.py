"""
PlanningService — Workflow store + state management.

Owns the in-memory workflow store (Phase 1 — DB persistence comes later).
Plan generation is handled by journey_builder.md via the conversational flow;
this service only manages workflow lifecycle and state transitions.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from models.tenant_config import TenantConfig

from reinvention_ai_integration_hub.core.planning_orchestrator import (
    PlanningFailedError,
)
from reinvention_ai_integration_hub.core.workflow_state_machine import (
    InvalidTransitionError,
    WorkflowStateMachine,
)
from reinvention_ai_integration_hub.models.planning import Plan, Workflow, WorkflowState
from reinvention_ai_integration_hub.repositories.workflow_repository import (
    WorkflowRepository,
)

logger = logging.getLogger(__name__)


class WorkflowNotFoundError(Exception):
    """Raised when a workflow_id is not in the store."""


class PlanningService:
    """
    Workflow store + state machine.

    One PlanningService instance is created per-tenant request in the router.
    The in-memory _workflows dict is module-level (simulated shared store) so
    workflows are visible across requests within the same process.

    Replace _WORKFLOW_STORE with a DB-backed repository in a future stage.
    """

    # Module-level store — all PlanningService instances share this in Stage A.
    _WORKFLOW_STORE: dict[str, Workflow] = {}

    def __init__(
        self,
        tenant_config: TenantConfig,
        repository: Optional[WorkflowRepository] = None,
    ):
        """Create a PlanningService.

        Pass a `WorkflowRepository` to persist workflows in Postgres. If omitted,
        the service falls back to the in-memory `_WORKFLOW_STORE` used in Stage A.
        """
        self.tenant_config = tenant_config
        self.state_machine = WorkflowStateMachine()
        self.repository = repository
        if self.repository is not None:
            logger.info(
                "[PLANNING_SERVICE] Using WorkflowRepository persistence for tenant %s",
                getattr(self.tenant_config, "tenant_id", "<unknown>"),
            )
        else:
            logger.info(
                "[PLANNING_SERVICE] Using in-memory Workflow store for tenant %s",
                getattr(self.tenant_config, "tenant_id", "<unknown>"),
            )

    # ------------------------------------------------------------------
    # Create workflow (no LLM call — conversation drives plan creation)
    # ------------------------------------------------------------------

    def create_workflow(self, goal: str, tenant_id: str) -> Workflow:
        """Create a new Workflow in THINKING state. No LLM call."""
        workflow = Workflow(tenant_id=tenant_id, goal=goal)
        self._save(workflow)
        logger.info(
            "[PLANNING_SERVICE] Created workflow %s for tenant %s",
            workflow.id,
            tenant_id,
        )
        return workflow

    # ------------------------------------------------------------------
    # Plan attachment (called when EXECUTION_PAYLOAD is detected in stream)
    # ------------------------------------------------------------------

    def attach_plan_and_ready(
        self, workflow_id: str, plan: Plan | None = None
    ) -> Workflow:
        """
        Transition THINKING → PLAN_READY, optionally attaching a formal Plan.
        Called when journey_builder.md produces an EXECUTION_PAYLOAD.
        
        NOTE: For Method1 flows, use attach_plan_stay_thinking() instead to
        skip the PLAN_READY state and allow direct approval from THINKING.
        """
        workflow = self.get_workflow(workflow_id)
        updates: dict = {"updated_at": datetime.utcnow()}
        if plan is not None:
            updates["plan"] = plan
        workflow = workflow.model_copy(update=updates)
        workflow = self.state_machine.transition(workflow, "plan_generated")
        self._save(workflow)
        logger.info("[PLANNING_SERVICE] Workflow %s → PLAN_READY", workflow.id)
        return workflow

    def attach_plan_stay_thinking(
        self, workflow_id: str, plan: Plan | None = None
    ) -> Workflow:
        """
        Attach a plan to the workflow but STAY in THINKING state.
        
        Used for Method1 flows where the Proposed Journey Plan is execution-ready
        and the user can approve directly from THINKING → APPROVED without going
        through PLAN_READY.
        
        The workflow stays in THINKING, awaiting user approval or refinement.
        """
        workflow = self.get_workflow(workflow_id)
        updates: dict = {"updated_at": datetime.utcnow()}
        if plan is not None:
            updates["plan"] = plan
        workflow = workflow.model_copy(update=updates)
        self._save(workflow)
        logger.info(
            "[PLANNING_SERVICE] Workflow %s — plan attached, staying in THINKING (Method1 flow)",
            workflow.id,
        )
        return workflow

    # ------------------------------------------------------------------
    # Replan (user modification request)
    # ------------------------------------------------------------------

    def reject_for_replan(
        self, workflow_id: str, modification_notes: str = ""
    ) -> Workflow:
        """
        Transition PLAN_READY → THINKING so the conversation can regenerate
        the plan with the user's modification context.
        """
        workflow = self.get_workflow(workflow_id)
        if modification_notes:
            existing = workflow.clarification_answers or ""
            separator = "\n\n" if existing else ""
            enriched = (
                existing
                + separator
                + f"User modification request: {modification_notes}"
            )
            workflow = workflow.model_copy(
                update={
                    "clarification_answers": enriched,
                    "pending_questions_xml": None,
                    "updated_at": datetime.utcnow(),
                }
            )
            self._save(workflow)
        workflow = self.state_machine.transition(workflow, "user_rejects")
        self._save(workflow)
        logger.info("[PLANNING_SERVICE] Workflow %s rejected for replan", workflow.id)
        return workflow

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get_workflow(self, workflow_id: str) -> Workflow:
        """Return current workflow state. Raises WorkflowNotFoundError if missing."""
        if self.repository is not None:
            logger.info(
                "[PLANNING_SERVICE] Retrieving workflow %s from repository", workflow_id
            )
            w = self.repository.get(workflow_id)
            if w is None:
                raise WorkflowNotFoundError(workflow_id)
            return w
        logger.info(
            "[PLANNING_SERVICE] Retrieving workflow %s from in-memory store",
            workflow_id,
        )
        w = self._WORKFLOW_STORE.get(workflow_id)
        if w is None:
            raise WorkflowNotFoundError(workflow_id)
        return w

    # ------------------------------------------------------------------
    # State transitions (triggered by API endpoints)
    # ------------------------------------------------------------------

    def approve(self, workflow_id: str) -> Workflow:
        """
        Transition to APPROVED state.
        
        Valid from:
        - THINKING → APPROVED (Method1 flows: user approves Proposed Journey Plan directly)
        - PLAN_READY → APPROVED (legacy non-Method1 flows)
        
        Raises InvalidTransitionError if the workflow is in an invalid state.
        """
        return self._apply_event(workflow_id, "user_approves")

    def reject(self, workflow_id: str) -> Workflow:
        """
        Transition PLAN_READY → THINKING (triggers re-planning on next call).
        Raises InvalidTransitionError if the workflow is not in PLAN_READY.
        """
        return self._apply_event(workflow_id, "user_rejects")

    def refine(self, workflow_id: str) -> Workflow:
        """
        Handle user refinement request — stays in THINKING state.
        
        For Method1 flows, when user requests changes to the Proposed Journey Plan,
        the workflow stays in THINKING and awaits user-provided refinement instructions.
        No state change occurs — this is a no-op transition for tracking purposes.
        """
        return self._apply_event(workflow_id, "user_refines")

    def replan(self, workflow_id: str) -> Workflow:
        """
        Transition back to THINKING so the conversation can regenerate the plan.
        Valid from PLAN_READY (via user_rejects) or APPROVED (via replan event).
        """
        workflow = self.get_workflow(workflow_id)
        if workflow.state == WorkflowState.PLAN_READY:
            return self._apply_event(workflow_id, "user_rejects")
        elif workflow.state == WorkflowState.APPROVED:
            return self._apply_event(workflow_id, "replan")
        else:
            raise InvalidTransitionError(
                from_state=workflow.state,
                event="replan",
                allowed=self.state_machine.allowed_events(workflow),
            )

    def pause(self, workflow_id: str) -> Workflow:
        """Transition LIVE → PAUSED."""
        return self._apply_event(workflow_id, "manual_pause")

    def resume(self, workflow_id: str) -> Workflow:
        """Transition PAUSED → LIVE."""
        return self._apply_event(workflow_id, "resume")

    def complete(self, workflow_id: str) -> Workflow:
        """Transition APPROVED → COMPLETE after successful execution/testing."""
        return self._apply_event(workflow_id, "testing_passes")

    def store_execution_payload(self, workflow_id: str, payload: dict) -> Workflow:
        """Attach the agent-matching execution_payload to the workflow for later retrieval."""
        workflow = self.get_workflow(workflow_id)
        updated = workflow.model_copy(update={"execution_payload": payload})
        self._save(updated)
        logger.info(
            "[PLANNING_SERVICE] Stored execution_payload for workflow %s (%d matches)",
            workflow_id,
            len(payload.get("matches", [])),
        )
        return updated

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _apply_event(self, workflow_id: str, event: str) -> Workflow:
        workflow = self.get_workflow(workflow_id)
        updated = self.state_machine.transition(workflow, event)
        self._save(updated)
        return updated

    def _save(self, workflow: Workflow) -> None:
        if self.repository is not None:
            logger.debug(
                "[PLANNING_SERVICE] Saving workflow %s via repository", workflow.id
            )
            self.repository.save(workflow)
            logger.info(
                "[PLANNING_SERVICE] Persisted workflow %s to repository", workflow.id
            )
        else:
            logger.debug(
                "[PLANNING_SERVICE] Saving workflow %s to in-memory store", workflow.id
            )
            self._WORKFLOW_STORE[workflow.id] = workflow
            logger.info(
                "[PLANNING_SERVICE] Stored workflow %s in in-memory store", workflow.id
            )
