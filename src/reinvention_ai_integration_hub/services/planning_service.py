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
from reinvention_ai_integration_hub.models.planning import (
    Plan,
    PlanSnapshot,
    Workflow,
    WorkflowState,
    WorkflowType,
)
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

    # Module-level plan-version store — survives DB round-trips within a server session.
    # Keyed by workflow_id; value is the ordered list of PlanSnapshots.
    # When the repository is in use, get_workflow() rehydrates plan_versions from here
    # so the DB not having a plan_versions column doesn't silently reset history.
    _PLAN_VERSIONS_STORE: dict[str, list] = {}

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

    def create_workflow(
        self,
        goal: str,
        tenant_id: str,
        workflow_type: WorkflowType = WorkflowType.METHOD1,
    ) -> Workflow:
        """Create a new Workflow in THINKING state. No LLM call."""
        workflow = Workflow(tenant_id=tenant_id, goal=goal, workflow_type=workflow_type)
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
            # Rehydrate plan_versions from the in-memory store — the DB schema does not
            # have a plan_versions column, so DB round-trips would otherwise silently
            # reset the version list to [] on every load.
            cached_versions = self._PLAN_VERSIONS_STORE.get(workflow_id)
            if cached_versions:
                w = w.model_copy(update={"plan_versions": cached_versions})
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
        Transition THINKING → APPROVED.
        Called when the user approves the Proposed Journey Plan.
        Raises InvalidTransitionError if the workflow is not in THINKING state.
        """
        return self._apply_event(workflow_id, "user_approves")

    def reject(self, workflow_id: str) -> Workflow:
        """
        Kept for state-machine completeness. Not used in normal Method1 flow.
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
        Transition APPROVED → THINKING so the conversation can regenerate the plan.
        """
        return self._apply_event(workflow_id, "replan")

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
        """Attach the agent-matching execution_payload to the workflow for later retrieval.

        Also appends an immutable PlanSnapshot to plan_versions so callers can
        reference any historical version by its 1-based version number.
        """
        workflow = self.get_workflow(workflow_id)
        next_version = len(workflow.plan_versions) + 1
        snapshot = PlanSnapshot(version=next_version, execution_payload=payload)
        updated = workflow.model_copy(
            update={
                "execution_payload": payload,
                "plan_versions": workflow.plan_versions + [snapshot],
            }
        )
        # Mirror the updated plan_versions list into the module-level store so
        # future get_workflow() calls (which re-load from DB and get plan_versions=[])
        # are immediately rehydrated with the full history.
        self._PLAN_VERSIONS_STORE[workflow_id] = updated.plan_versions
        self._save(updated)
        logger.info(
            "[PLANNING_SERVICE] Stored execution_payload v%d for workflow %s (%d matches)",
            next_version,
            workflow_id,
            len(payload.get("matches", [])),
        )
        return updated

    def get_plan_version(self, workflow_id: str, version: int) -> dict | None:
        """Return the execution_payload for a specific 1-based plan version, or None."""
        workflow = self.get_workflow(workflow_id)
        for snapshot in workflow.plan_versions:
            if snapshot.version == version:
                return snapshot.execution_payload
        return None

    def restore_execution_payload(self, workflow_id: str, payload: dict) -> Workflow:
        """Overwrite execution_payload with a restored historical snapshot.

        Unlike store_execution_payload this does NOT create a new PlanSnapshot —
        it simply overwrites execution_payload so a subsequent approve_and_execute
        turn reads the correct payload from the DB record.
        """
        workflow = self.get_workflow(workflow_id)
        updated = workflow.model_copy(update={"execution_payload": payload})
        self._save(updated)
        logger.info(
            "[PLANNING_SERVICE] Restored execution_payload for workflow %s (%d matches)",
            workflow_id,
            len(payload.get("matches", [])),
        )
        return updated

    def apply_agent_override(
        self,
        workflow_id: str,
        step_number: str,
        selected_agent_id: str,
        plan_version: int | None = None,
    ) -> tuple[Workflow, dict]:
        """Swap a secondaryAgent into the primary slot for the given step.

        Locates the match by stepNumber, validates the selected agent exists
        in secondaryAgents, performs the swap in-place (old primary is demoted
        into the secondaryAgents list), and persists the updated payload as a
        new plan version via store_execution_payload.

        Returns the updated Workflow and a metadata dict with swap details.

        Raises:
            WorkflowNotFoundError: workflow or execution_payload not found.
            ValueError: with error-code prefix (STEP_NOT_FOUND,
                        AGENT_NOT_IN_SECONDARY, ALREADY_PRIMARY).
        """
        import copy

        workflow = self.get_workflow(workflow_id)

        # Resolve the payload to operate on.
        payload: dict | None = None
        if plan_version is not None:
            payload = self.get_plan_version(workflow_id, plan_version)
        if payload is None:
            payload = workflow.execution_payload
        if payload is None:
            raise WorkflowNotFoundError(
                f"No execution_payload found for workflow {workflow_id}"
            )

        payload = copy.deepcopy(payload)
        matches: list = payload.get("matches", [])

        # Locate the target step match.
        target_idx: int | None = None
        for i, match in enumerate(matches):
            sn = (
                match.get("stepNumber")
                or match.get("step_number")
                or match.get("StepNumber")
                or ""
            )
            if sn == step_number:
                target_idx = i
                break

        if target_idx is None:
            raise ValueError(
                f"STEP_NOT_FOUND: step '{step_number}' not found in execution_payload"
            )

        target_match = matches[target_idx]
        current_primary: dict = target_match.get("primaryAgent") or {}

        # Idempotent: already the primary agent.
        if current_primary.get("agentId") == selected_agent_id:
            current_version = len(workflow.plan_versions)
            logger.info(
                "[PLANNING_SERVICE] Agent override no-op: %r is already primary "
                "for step %r (workflow %s)",
                selected_agent_id,
                step_number,
                workflow_id,
            )
            return workflow, {
                "already_primary": True,
                "step_number": step_number,
                "previous_primary_agent_id": selected_agent_id,
                "new_primary_agent_id": selected_agent_id,
                "plan_version": current_version,
            }

        # Find the selected agent in secondaryAgents.
        secondary_agents: list = target_match.get("secondaryAgents") or []
        selected_idx: int | None = None
        for j, entry in enumerate(secondary_agents):
            agent_obj = entry.get("agent") or {}
            if agent_obj.get("agentId") == selected_agent_id:
                selected_idx = j
                break

        if selected_idx is None:
            raise ValueError(
                f"AGENT_NOT_IN_SECONDARY: agent '{selected_agent_id}' is not in "
                f"secondaryAgents for step '{step_number}'"
            )

        # Perform the swap.
        selected_entry = secondary_agents[selected_idx]
        old_primary_agent = target_match.get("primaryAgent")
        old_primary_score = target_match.get("primaryScore")
        old_justification = target_match.get("justification")

        target_match["primaryAgent"] = selected_entry.get("agent")
        target_match["primaryScore"] = selected_entry.get("score")
        target_match["justification"] = selected_entry.get("justification")

        # Demote the old primary into the slot previously occupied by the new primary.
        new_secondaries = list(secondary_agents)
        new_secondaries[selected_idx] = {
            "agent": old_primary_agent,
            "score": old_primary_score,
            "justification": old_justification,
        }
        target_match["secondaryAgents"] = new_secondaries
        matches[target_idx] = target_match
        payload["matches"] = matches

        # Persist as a new plan version.
        updated_workflow = self.store_execution_payload(workflow_id, payload)
        new_version = len(updated_workflow.plan_versions)
        old_agent_id = (old_primary_agent or {}).get("agentId", "")

        logger.info(
            "[PLANNING_SERVICE] Agent override applied: step=%r, %r → %r (v%d) for workflow %s",
            step_number,
            old_agent_id,
            selected_agent_id,
            new_version,
            workflow_id,
        )
        return updated_workflow, {
            "already_primary": False,
            "step_number": step_number,
            "previous_primary_agent_id": old_agent_id,
            "new_primary_agent_id": selected_agent_id,
            "plan_version": new_version,
        }

    def clear_step_agent(
        self,
        workflow_id: str,
        step_number: str,
        plan_version: int | None = None,
    ) -> tuple[Workflow, dict]:
        """Clear the primary agent for a step (Remove Mapping action).

        Locates the match by stepNumber, moves the current primaryAgent into
        secondaryAgents (preserving it for potential swap-back), sets primaryAgent
        to None, and persists the updated payload as a new plan version.

        The demoted agent appears in "Other Matching Agents" so the user can
        restore it or swap it for another.

        Returns the updated Workflow and a metadata dict with clearing details.

        Raises:
            WorkflowNotFoundError: workflow or execution_payload not found.
            ValueError: with error-code prefix (STEP_NOT_FOUND, ALREADY_UNASSIGNED).
        """
        import copy

        workflow = self.get_workflow(workflow_id)

        # Resolve the payload to operate on.
        payload: dict | None = None
        if plan_version is not None:
            payload = self.get_plan_version(workflow_id, plan_version)
        if payload is None:
            payload = workflow.execution_payload
        if payload is None:
            raise WorkflowNotFoundError(
                f"No execution_payload found for workflow {workflow_id}"
            )

        payload = copy.deepcopy(payload)
        matches: list = payload.get("matches", [])

        # Locate the target step match.
        target_idx: int | None = None
        for i, match in enumerate(matches):
            sn = (
                match.get("stepNumber")
                or match.get("step_number")
                or match.get("StepNumber")
                or ""
            )
            if sn == step_number:
                target_idx = i
                break

        if target_idx is None:
            raise ValueError(
                f"STEP_NOT_FOUND: step '{step_number}' not found in execution_payload"
            )

        target_match = matches[target_idx]
        current_primary: dict = target_match.get("primaryAgent") or {}

        # Idempotent: already unassigned.
        if not current_primary or not current_primary.get("agentId"):
            current_version = len(workflow.plan_versions)
            logger.info(
                "[PLANNING_SERVICE] Clear agent no-op: step %r already has no primary agent "
                "(workflow %s)",
                step_number,
                workflow_id,
            )
            return workflow, {
                "already_unassigned": True,
                "step_number": step_number,
                "cleared_agent_id": None,
                "plan_version": current_version,
            }

        # Move current primary to secondaryAgents.
        secondary_agents: list = target_match.get("secondaryAgents") or []
        cleared_agent_id = current_primary.get("agentId", "")
        cleared_score = target_match.get("primaryScore")
        cleared_justification = target_match.get("justification")

        # Append the cleared agent to the secondary list.
        new_secondaries = list(secondary_agents)
        new_secondaries.append({
            "agent": current_primary,
            "score": cleared_score,
            "justification": cleared_justification,
        })

        # Clear the primary agent.
        target_match["primaryAgent"] = None
        target_match["primaryScore"] = None
        target_match["justification"] = None
        target_match["secondaryAgents"] = new_secondaries
        matches[target_idx] = target_match
        payload["matches"] = matches

        # Persist as a new plan version.
        updated_workflow = self.store_execution_payload(workflow_id, payload)
        new_version = len(updated_workflow.plan_versions)

        logger.info(
            "[PLANNING_SERVICE] Clear agent: step=%r, cleared %r (v%d) for workflow %s",
            step_number,
            cleared_agent_id,
            new_version,
            workflow_id,
        )
        return updated_workflow, {
            "already_unassigned": False,
            "step_number": step_number,
            "cleared_agent_id": cleared_agent_id,
            "plan_version": new_version,
        }

    def map_agent(
        self,
        workflow_id: str,
        step_number: str,
        agent_metadata: dict,
        plan_version: int | None = None,
    ) -> tuple[Workflow, dict]:
        """Map a given agent into the primary slot for a step (mapAgent action).

        Unlike :meth:`apply_agent_override`, the agent does NOT need to already
        be in ``secondaryAgents`` — ``agent_metadata`` is the fully-resolved
        primaryAgent dict (registry metadata, or a minimal {agentId, agentName}
        fallback). Any existing primary agent is demoted into ``secondaryAgents``
        and the new agent is removed from ``secondaryAgents`` if it was present
        there (so it never appears twice). Persisted as a new plan version.

        Returns the updated Workflow and a metadata dict with mapping details.

        Raises:
            WorkflowNotFoundError: workflow or execution_payload not found.
            ValueError: with error-code prefix (STEP_NOT_FOUND, INVALID_AGENT).
        """
        import copy

        new_agent_id = (agent_metadata or {}).get("agentId")
        if not new_agent_id:
            raise ValueError(
                "INVALID_AGENT: agent_metadata must contain an 'agentId'"
            )

        workflow = self.get_workflow(workflow_id)

        # Resolve the payload to operate on.
        payload: dict | None = None
        if plan_version is not None:
            payload = self.get_plan_version(workflow_id, plan_version)
        if payload is None:
            payload = workflow.execution_payload
        if payload is None:
            raise WorkflowNotFoundError(
                f"No execution_payload found for workflow {workflow_id}"
            )

        payload = copy.deepcopy(payload)
        matches: list = payload.get("matches", [])

        # Locate the target step match.
        target_idx: int | None = None
        for i, match in enumerate(matches):
            sn = (
                match.get("stepNumber")
                or match.get("step_number")
                or match.get("StepNumber")
                or ""
            )
            if sn == step_number:
                target_idx = i
                break

        if target_idx is None:
            raise ValueError(
                f"STEP_NOT_FOUND: step '{step_number}' not found in execution_payload"
            )

        target_match = matches[target_idx]
        current_primary: dict = target_match.get("primaryAgent") or {}

        # Idempotent: already the primary agent.
        if current_primary.get("agentId") == new_agent_id:
            current_version = len(workflow.plan_versions)
            logger.info(
                "[PLANNING_SERVICE] mapAgent no-op: %r is already primary "
                "for step %r (workflow %s)",
                new_agent_id,
                step_number,
                workflow_id,
            )
            return workflow, {
                "already_primary": True,
                "step_number": step_number,
                "previous_primary_agent_id": new_agent_id,
                "new_primary_agent_id": new_agent_id,
                "plan_version": current_version,
            }

        secondary_agents: list = target_match.get("secondaryAgents") or []

        # If the incoming agent already sits in secondaryAgents, pull it out
        # (carry its score/justification forward) so it isn't listed twice.
        new_secondaries: list = []
        carried_score = None
        carried_justification = None
        for entry in secondary_agents:
            agent_obj = entry.get("agent") or {}
            if agent_obj.get("agentId") == new_agent_id:
                carried_score = entry.get("score")
                carried_justification = entry.get("justification")
                continue
            new_secondaries.append(entry)

        # Demote the old primary into secondaryAgents (preserve for swap-back).
        old_primary_agent = target_match.get("primaryAgent")
        old_agent_id = (old_primary_agent or {}).get("agentId", "")
        if old_primary_agent and old_agent_id:
            new_secondaries.append({
                "agent": old_primary_agent,
                "score": target_match.get("primaryScore"),
                "justification": target_match.get("justification"),
            })

        # Promote the mapped agent to primary.
        target_match["primaryAgent"] = agent_metadata
        target_match["primaryScore"] = carried_score
        target_match["justification"] = (
            carried_justification or "Manually mapped by user"
        )
        target_match["secondaryAgents"] = new_secondaries
        matches[target_idx] = target_match
        payload["matches"] = matches

        # Persist as a new plan version.
        updated_workflow = self.store_execution_payload(workflow_id, payload)
        new_version = len(updated_workflow.plan_versions)

        logger.info(
            "[PLANNING_SERVICE] mapAgent applied: step=%r, %r → %r (v%d) for workflow %s",
            step_number,
            old_agent_id,
            new_agent_id,
            new_version,
            workflow_id,
        )
        return updated_workflow, {
            "already_primary": False,
            "step_number": step_number,
            "previous_primary_agent_id": old_agent_id,
            "new_primary_agent_id": new_agent_id,
            "plan_version": new_version,
        }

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
