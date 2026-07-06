"""
Journey Store Workflow — Temporal as Database
=============================================

A long-running Temporal workflow that holds the journey payload and state
as durable workflow state. This replaces a traditional database for
execution-related data.

Planning state (managed by JB via HTTP signals):
  THINKING   → initial state; LLM is building the plan
  PLAN_READY → plan generated and attached; awaiting user review
  APPROVED   → user approved the plan; ready for execution
  COMPLETE   → all steps executed; journey closed

Execution state (managed by execution workflow):
  running / success / failed / cancelled

Operations:
- Signal ``attach_plan``            — attach plan + payload, status → PLAN_READY
- Signal ``approve_plan``           — status PLAN_READY → APPROVED
- Signal ``reject_plan``            — status PLAN_READY → THINKING (clear plan)
- Signal ``reject_for_replan``      — status PLAN_READY → THINKING (with notes)
- Signal ``update_thinking_state``  — update clarification metadata
- Signal ``update_payload``         — updates payload (existing, for PATCH)
- Signal ``cancel``                 — sets cancelled state and terminates
- Signal ``set_execution_workflow_id`` — links the execution workflow
- Query  ``get_payload``            — returns current payload
- Query  ``get_state``              — returns journey status and step progress
- Query  ``get_step_result``        — returns result for a specific step

Workflow ID format: ``journey-{tenant_id}-{journey_id}``
Namespace: ``execution``
"""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from typing import Any

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    import logging

    logger = logging.getLogger(__name__)

# Planning status constants — match JB's WorkflowState enum values (uppercase)
_STATUS_THINKING = "THINKING"
_STATUS_PLAN_READY = "PLAN_READY"
_STATUS_APPROVED = "APPROVED"
_STATUS_COMPLETE = "COMPLETE"

# Idle TTL read at module level (outside workflow sandbox) to avoid
# Temporal's deterministic sandbox restriction on os.getenv.
_DEFAULT_IDLE_TTL_HOURS = int(os.getenv("JOURNEY_STORE_IDLE_TTL_HOURS", "168"))


def _external_journey_id() -> str:
    """Return public journey id (WF_...) from internal workflow id."""
    wf_id = workflow.info().workflow_id
    if wf_id.startswith("journey-"):
        parts = wf_id.split("-", 2)
        if len(parts) == 3:
            return parts[2]
    return wf_id


@workflow.defn
class JourneyStoreWorkflow:
    """
    Durable journey store backed by Temporal workflow state.

    This workflow runs indefinitely until the journey is completed,
    cancelled, or explicitly terminated. It holds the payload and
    tracks both planning state and execution state via signals.
    """

    def __init__(self) -> None:
        self._payload: dict[str, Any] = {}
        self._status: str = _STATUS_THINKING
        # Initialized in run() using workflow.now() for deterministic workflow time.
        self._created_at: str = ""
        self._updated_at: str = ""
        self._execution_workflow_id: str | None = None
        self._cancelled: bool = False

        # Planning state fields (populated by JB via HTTP planning signals)
        self._plan: dict[str, Any] | None = None
        self._pending_questions_xml: str | None = None
        self._clarification_answers: str | None = None
        self._clarification_round: int = 0
        self._indicative_context: dict[str, Any] | None = None  # Metadata from indicative journey phase

        # Step-level results reported by the execution workflow
        self._step_results: dict[str, dict[str, Any]] = {}

        # Execution summary (updated by execution workflow signals)
        self._steps_completed: int = 0
        self._steps_failed: int = 0
        self._steps_skipped: int = 0
        self._total_steps: int = 0
        self._current_step: str | None = None

        # HITL state
        self._awaiting_selection: bool = False
        self._awaiting_approval_for: str | None = None

        # Idle TTL: auto-expire if no signal received within this window.
        # Read from module-level constant; default 7 days (168 hours).
        self._idle_ttl_hours: int = _DEFAULT_IDLE_TTL_HOURS

    @workflow.run
    async def run(
        self,
        tenant_id: str,
        journey_id: str,
        initial_payload: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Run the journey store workflow.

        Blocks until the journey reaches a terminal state (success, failed,
        cancelled). Starts in THINKING state waiting for planning signals.
        """
        self._payload = initial_payload
        self._status = _STATUS_THINKING
        self._created_at = workflow.now().isoformat()
        self._updated_at = self._created_at

        workflow.logger.info(
            f"Journey store started: journey={journey_id}, tenant={tenant_id}"
        )

        # Wait until terminal state with a rolling idle TTL.
        # If no signal updates _updated_at within the TTL window the
        # journey is considered abandoned and auto-expires.
        _last_seen_updated = self._updated_at
        while True:
            try:
                await workflow.wait_condition(
                    lambda: self._status in ("cancelled", _STATUS_COMPLETE),
                    timeout=timedelta(hours=self._idle_ttl_hours),
                )
                break  # Terminal state reached normally
            except TimeoutError:
                if self._updated_at == _last_seen_updated:
                    # No activity since last check — auto-expire
                    self._status = "cancelled"
                    self._cancelled = True
                    workflow.logger.warning(
                        f"Journey {journey_id} idle for {self._idle_ttl_hours}h "
                        f"with no signals — auto-expired"
                    )
                    break
                # There was activity — reset and keep waiting
                _last_seen_updated = self._updated_at
                workflow.logger.info(
                    f"Journey {journey_id} idle TTL check passed — "
                    f"activity detected, resetting timer"
                )

        workflow.logger.info(
            f"Journey store completed: journey={journey_id}, status={self._status}"
        )

        return {
            "journey_id": journey_id,
            "status": self._status,
            "steps_completed": self._steps_completed,
            "steps_failed": self._steps_failed,
            "steps_skipped": self._steps_skipped,
            "total_steps": self._total_steps,
        }

    # ── Planning Signals (called by JB via HTTP planning routes) ─────

    @workflow.signal
    async def attach_plan(self, data: dict[str, Any]) -> None:
        """Attach plan + execution payload and advance to PLAN_READY.

        Preserves the prior payload's top-level ``metadata`` block when
        overwriting with ``execution_payload`` so journey-level state
        (e.g. ITSM ``repo_url`` / ``branch`` / ``github_token`` set via
        an earlier ``update_payload`` signal) is not silently dropped on
        plan attach.  Caller-supplied metadata on ``execution_payload``
        always wins on key conflict so the caller can still override.
        """
        if self._status not in (_STATUS_THINKING, _STATUS_APPROVED, _STATUS_PLAN_READY):
            workflow.logger.warning(
                f"attach_plan called in status={self._status}, expected THINKING/APPROVED — ignoring"
            )
            return
        self._plan = data.get("plan")
        if "execution_payload" in data:
            _prev_metadata: dict[str, Any] = (
                self._payload.get("metadata") if isinstance(self._payload, dict) else {}
            ) or {}
            self._payload = data["execution_payload"] or {}
            if _prev_metadata and isinstance(self._payload, dict):
                # Merge: new payload's metadata (if any) wins on key
                # conflict; preserved keys fill in the rest.
                _new_metadata = self._payload.get("metadata") or {}
                _merged_metadata = {**_prev_metadata, **_new_metadata}
                if _merged_metadata:
                    self._payload["metadata"] = _merged_metadata
                    workflow.logger.info(
                        "attach_plan preserved metadata keys: %s",
                        list(_merged_metadata.keys()),
                    )
        self._status = _STATUS_PLAN_READY
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Plan attached — status: PLAN_READY")

    @workflow.signal
    async def approve_plan(self) -> None:
        """Advance from THINKING/PLAN_READY to APPROVED."""
        if self._status not in (_STATUS_THINKING, _STATUS_PLAN_READY):
            workflow.logger.warning(
                f"approve_plan called in status={self._status}, expected THINKING/PLAN_READY — ignoring"
            )
            return
        self._status = _STATUS_APPROVED
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Plan approved — status: APPROVED")

    @workflow.signal
    async def reject_plan(self) -> None:
        """Reject plan — revert from PLAN_READY or APPROVED to THINKING and clear plan."""
        if self._status not in (_STATUS_PLAN_READY, _STATUS_APPROVED):
            workflow.logger.warning(
                f"reject_plan called in status={self._status}, expected PLAN_READY/APPROVED — ignoring"
            )
            return
        self._plan = None
        self._status = _STATUS_THINKING
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Plan rejected — status: THINKING")

    @workflow.signal
    async def reject_for_replan(self, updates: dict[str, Any]) -> None:
        """Reject plan with clarification notes — revert to THINKING."""
        if self._status not in (_STATUS_PLAN_READY, _STATUS_APPROVED):
            workflow.logger.warning(
                f"reject_for_replan called in status={self._status}, expected PLAN_READY/APPROVED — ignoring"
            )
            return
        self._plan = None
        if "pending_questions_xml" in updates:
            self._pending_questions_xml = updates["pending_questions_xml"]
        if "clarification_answers" in updates:
            self._clarification_answers = updates["clarification_answers"]
        if "clarification_round" in updates:
            self._clarification_round = updates["clarification_round"]
        self._status = _STATUS_THINKING
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Plan rejected for replan — status: THINKING")

    @workflow.signal
    async def update_thinking_state(self, updates: dict[str, Any]) -> None:
        """Update clarification metadata without changing status."""
        if "pending_questions_xml" in updates:
            self._pending_questions_xml = updates["pending_questions_xml"]
        if "clarification_answers" in updates:
            self._clarification_answers = updates["clarification_answers"]
        if "clarification_round" in updates:
            self._clarification_round = updates["clarification_round"]
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Thinking state updated")

    @workflow.signal
    async def set_indicative_context(self, context: dict[str, Any]) -> None:
        """Persist indicative journey metadata for cross-pod retrieval decisions."""
        self._indicative_context = context
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info(f"Indicative context set: {context}")

    @workflow.signal
    async def complete_planning(self) -> None:
        """Mark planning as COMPLETE after all execution steps finish."""
        if self._status not in (_STATUS_APPROVED, "running", "success"):
            workflow.logger.warning(
                f"complete_planning called in status={self._status} — ignoring"
            )
            return
        self._status = _STATUS_COMPLETE
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Planning completed — status: COMPLETE")

    # ── Execution Signals ──────────────────────────────────────────────

    @workflow.signal
    async def update_payload(self, payload: dict[str, Any]) -> None:
        """Update the stored journey payload."""
        if self._status == _STATUS_COMPLETE:
            workflow.logger.warning(
                "update_payload called on COMPLETE journey — ignoring"
            )
            return
        self._payload = payload
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info("Journey payload updated")

    @workflow.signal
    async def cancel(self) -> None:
        """Cancel the journey."""
        self._status = "cancelled"
        self._cancelled = True
        workflow.logger.info("Journey cancelled via signal")

    @workflow.signal
    async def set_execution_workflow_id(self, workflow_id: str) -> None:
        """Link the execution workflow ID for cross-referencing."""
        self._execution_workflow_id = workflow_id
        self._status = "running"
        workflow.logger.info(f"Linked execution workflow: {workflow_id}")

    @workflow.signal
    async def revert_to_approved(self) -> None:
        """Revert to APPROVED after partial or failed execution.

        Allows the journey to be re-executed or updated without re-creating it.
        Only valid from execution states (running, success, failed).
        """
        if self._status in ("running", "success", "failed"):
            previous_status = self._status
            self._status = _STATUS_APPROVED
            self._execution_workflow_id = None
            self._current_step = None
            self._updated_at = workflow.now().isoformat()
            workflow.logger.info(
                f"Reverted to APPROVED (was {previous_status}) — "
                f"steps_completed={self._steps_completed}, "
                f"steps_failed={self._steps_failed}"
            )
        else:
            workflow.logger.warning(
                f"revert_to_approved called in status={self._status} — ignoring"
            )

    @workflow.signal
    async def rerun(self, data: dict[str, Any]) -> None:
        """Rerun signal — transition COMPLETE → APPROVED for re-execution.

        Clears step results based on the scope of the rerun:
        - If ``step_ids`` provided: clear only those step results.
        - If ``phase_ids`` provided: clear step results belonging to those phases.
        - If neither provided: clear ALL step results (full rerun).

        Increments ``rerun_count`` in journey metadata for audit trail.
        """
        if self._status != _STATUS_COMPLETE:
            workflow.logger.warning(
                f"rerun signal called in status={self._status}, expected COMPLETE — ignoring"
            )
            return

        step_ids: list[str] | None = data.get("step_ids")
        phase_ids: list[str] | None = data.get("phase_ids")

        # Determine which step results to clear
        if step_ids:
            for sid in step_ids:
                self._step_results.pop(sid, None)
            workflow.logger.info(
                f"Rerun: cleared {len(step_ids)} step result(s) by step_ids"
            )
        elif phase_ids:
            # Resolve step_ids belonging to the requested phases from the plan
            steps_to_clear: list[str] = []
            if self._plan:
                plan_phases = self._plan.get("phases", [])
                for phase in plan_phases:
                    if phase.get("phase_id") in phase_ids:
                        for step in phase.get("steps", []):
                            sid = step.get("step_id")
                            if sid:
                                steps_to_clear.append(sid)
            for sid in steps_to_clear:
                self._step_results.pop(sid, None)
            workflow.logger.info(
                f"Rerun: cleared {len(steps_to_clear)} step result(s) "
                f"for phase_ids={phase_ids}"
            )
        else:
            # Full rerun — clear all step results
            self._step_results.clear()
            workflow.logger.info("Rerun: cleared ALL step results (full rerun)")

        # Reset execution counters
        self._steps_completed = 0
        self._steps_failed = 0
        self._steps_skipped = 0
        self._current_step = None
        self._execution_workflow_id = None

        # Increment rerun_count in payload metadata for audit trail
        if "metadata" not in self._payload:
            self._payload["metadata"] = {}
        rerun_count = self._payload["metadata"].get("rerun_count", 0) + 1
        self._payload["metadata"]["rerun_count"] = rerun_count

        # Transition to APPROVED
        self._status = _STATUS_APPROVED
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info(
            f"Rerun: transitioned COMPLETE → APPROVED " f"(rerun_count={rerun_count})"
        )

    @workflow.signal
    async def update_execution_state(self, state: dict[str, Any]) -> None:
        """
        Update execution progress from the execution workflow.

        Expected keys: status, current_step, steps_completed, steps_failed,
        steps_skipped, total_steps, awaiting_selection, awaiting_approval_for
        """
        if "status" in state:
            self._status = state["status"]
        if "current_step" in state:
            self._current_step = state["current_step"]
        if "steps_completed" in state:
            self._steps_completed = state["steps_completed"]
        if "steps_failed" in state:
            self._steps_failed = state["steps_failed"]
        if "steps_skipped" in state:
            self._steps_skipped = state["steps_skipped"]
        if "total_steps" in state:
            self._total_steps = state["total_steps"]
        if "awaiting_selection" in state:
            self._awaiting_selection = state["awaiting_selection"]
        if "awaiting_approval_for" in state:
            self._awaiting_approval_for = state["awaiting_approval_for"]
        self._updated_at = workflow.now().isoformat()

    @workflow.signal
    async def report_step_result(self, result: dict[str, Any]) -> None:
        """Store a step result reported by the execution workflow."""
        step_id = result.get("step_id")
        if step_id:
            self._step_results[step_id] = result
            self._updated_at = workflow.now().isoformat()

    @workflow.signal
    async def update_step_output(self, payload: dict[str, Any]) -> None:
        """Update a completed step's output text.

        Allows users to edit step output between manual executions so
        subsequent steps receive the modified content as previous_results.

        Payload: {"step_id": "...", "output": "..."}
        """
        step_id = payload.get("step_id")
        output = payload.get("output")
        if not step_id or output is None:
            workflow.logger.warning(
                "update_step_output signal received without step_id/output — ignoring"
            )
            return
        if step_id not in self._step_results:
            workflow.logger.warning(
                f"update_step_output: step_id={step_id} not found in results"
            )
            return
        self._step_results[step_id]["output"] = output
        self._updated_at = workflow.now().isoformat()
        workflow.logger.info(
            f"Step output updated in store: step_id={step_id}, "
            f"new_length={len(output)}"
        )

    # ── Queries ───────────────────────────────────────────────────────

    @workflow.query
    def get_payload(self) -> dict[str, Any]:
        """Return the current journey payload."""
        return {
            "journey_id": _external_journey_id(),
            "payload": self._payload,
            "created_at": self._created_at,
            "updated_at": self._updated_at,
        }

    @workflow.query
    def get_state(self) -> dict[str, Any]:
        """Return the current journey state (planning + execution)."""
        return {
            "journey_id": _external_journey_id(),
            "status": self._status,
            # Planning fields
            "plan": self._plan,
            "pending_questions_xml": self._pending_questions_xml,
            "clarification_answers": self._clarification_answers,
            "clarification_round": self._clarification_round,
            # Execution fields
            "current_step": self._current_step,
            "steps_completed": self._steps_completed,
            "steps_failed": self._steps_failed,
            "steps_skipped": self._steps_skipped,
            "total_steps": self._total_steps,
            "awaiting_selection": self._awaiting_selection,
            "awaiting_approval_for": self._awaiting_approval_for,
            "execution_workflow_id": self._execution_workflow_id,
            "indicative_context": self._indicative_context,
            "created_at": self._created_at,
            "updated_at": self._updated_at,
        }

    @workflow.query
    def get_step_result(self) -> dict[str, dict[str, Any]]:
        """Return all step results. Caller filters by step_id."""
        return dict(self._step_results)
