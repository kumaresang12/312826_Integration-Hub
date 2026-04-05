"""
WorkflowStateMachine — enforces allowed transitions for Cluster 4 workflows.

All state changes MUST go through WorkflowStateMachine.transition().
Direct assignment to workflow.state is forbidden so the lifecycle is never bypassed.
"""

from __future__ import annotations

import logging
from datetime import datetime

from reinvention_ai_integration_hub.models.planning import Workflow, WorkflowState

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Transition table  (from_state → event → to_state)
# ---------------------------------------------------------------------------

TRANSITION_MAP: dict[WorkflowState, dict[str, WorkflowState]] = {
    WorkflowState.THINKING: {
        "plan_generated": WorkflowState.PLAN_READY,
        # plan_generated with hard errors stays in THINKING — caller re-raises
        # or retries; the state machine simply rejects if called incorrectly.
        # Direct approval from THINKING (Method1 flows skip PLAN_READY)
        "user_approves": WorkflowState.APPROVED,
        # Refinement requests stay in THINKING (no state change needed)
        "user_refines": WorkflowState.THINKING,
    },
    WorkflowState.PLAN_READY: {
        "user_approves": WorkflowState.APPROVED,
        "user_rejects": WorkflowState.THINKING,
    },
    WorkflowState.APPROVED: {
        "testing_passes": WorkflowState.COMPLETE,
        "replan": WorkflowState.THINKING,
    },
    WorkflowState.COMPLETE: {
        "promoted": WorkflowState.LIVE,
    },
    WorkflowState.LIVE: {
        "error": WorkflowState.PAUSED,
        "manual_pause": WorkflowState.PAUSED,
    },
    WorkflowState.PAUSED: {
        "resume": WorkflowState.LIVE,
        "replan": WorkflowState.THINKING,
    },
}


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------


class InvalidTransitionError(Exception):
    """Raised when an event is not valid from the workflow's current state."""

    def __init__(self, from_state: WorkflowState, event: str, allowed: list[str]):
        self.from_state = from_state
        self.event = event
        self.allowed = allowed
        super().__init__(
            f"Cannot apply event '{event}' to workflow in state '{from_state.value}'. "
            f"Allowed events from this state: {allowed or ['(none)']}"
        )


# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------


class WorkflowStateMachine:
    """
    Pure-logic, dependency-free state machine.
    Mutates and returns a copy of the workflow (doesn't persist — that's PlanningService's job).
    """

    def transition(self, workflow: Workflow, event: str) -> Workflow:
        """
        Apply *event* to *workflow* and return an updated workflow copy.
        Raises InvalidTransitionError if the event is not valid.
        """
        allowed = self._allowed_events(workflow.state)

        if event not in allowed:
            raise InvalidTransitionError(
                from_state=workflow.state,
                event=event,
                allowed=list(allowed.keys()),
            )

        next_state = allowed[event]

        logger.info(
            "[STATE_MACHINE] Workflow %s: %s --[%s]--> %s",
            workflow.id,
            workflow.state.value,
            event,
            next_state.value,
        )

        updated = workflow.model_copy(
            update={
                "state": next_state,
                "updated_at": datetime.utcnow(),
            }
        )
        return updated

    def can_transition(self, workflow: Workflow, event: str) -> bool:
        """Return True if *event* is valid in the workflow's current state."""
        return event in self._allowed_events(workflow.state)

    def allowed_events(self, workflow: Workflow) -> list[str]:
        """Return the list of event names valid right now."""
        return list(self._allowed_events(workflow.state).keys())

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _allowed_events(state: WorkflowState) -> dict[str, WorkflowState]:
        return TRANSITION_MAP.get(state, {})
