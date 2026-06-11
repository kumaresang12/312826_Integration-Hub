"""
Human-in-the-Loop (HITL) handler for journey execution workflow.

Encapsulates HITL state management, step selection resolution, and
approval gate logic. Extracted from JourneyExecutionWorkflow for SRP.
"""

from datetime import timedelta
from typing import Any

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from executor.models import (
        HITLDecision,
        HITLStepConfig,
        NormalizedStep,
        StepEvent,
        StepEventType,
    )
    from executor.temporal.dag_utils import (
        build_execution_dag,
        expand_selection_with_deps,
    )


class HITLHandler:
    """Manages all human-in-the-loop state and operations for a workflow run."""

    def __init__(self, emit_event_fn) -> None:
        self._emit_event = emit_event_fn
        self.selection_received: bool = False
        self.selected_step_ids: set[str] | None = None
        self.all_steps: list[dict[str, Any]] = []
        self.pending_approvals: dict[str, HITLDecision] = {}
        self.awaiting_approval_for: str | None = None
        self.awaiting_selection: bool = False

    def resolve_selection(
        self,
        steps: list[dict[str, Any]],
        phases: list[str],
        step_ids: list[str],
    ) -> set[str] | None:
        """
        Resolve a {phases, step_ids} selection payload into a concrete set of
        step_id strings.  Returns None (meaning "run all") when both lists are
        empty.

        Step ID matching is normalised: the caller may pass any of these formats
        and they will all correctly match ``"Step: 18"`` in the plan:
            "18", "step 18", "Step 18", "Step: 18", "step-18"
        """
        import re as _re

        def _extract_num(s: str) -> str | None:
            """Pull the leading/only integer out of a step reference."""
            m = _re.search(r"(\d+)", str(s))
            return m.group(1) if m else None

        # Build a lookup: numeric string → canonical step_id from the plan
        # e.g. {"1": "Step: 1", "18": "Step: 18", ...}
        num_to_step_id: dict[str, str] = {}
        for s in steps:
            sid = s.get("step_id")
            if sid:
                n = _extract_num(sid)
                if n:
                    num_to_step_id[n] = sid

        # Resolve explicit step_ids using normalised matching
        resolved: set[str] = set()
        for raw in step_ids:
            raw_str = str(raw).strip()
            # Try exact match first (e.g. caller already has "Step: 18")
            if any(s.get("step_id") == raw_str for s in steps):
                resolved.add(raw_str)
            else:
                # Fall back to numeric match
                n = _extract_num(raw_str)
                if n and n in num_to_step_id:
                    resolved.add(num_to_step_id[n])

        phases = [str(p) for p in phases]  # normalise — callers may pass ints from JSON
        if phases:
            for s in steps:
                step_phase = s.get("phase") or ""
                for p in phases:
                    if (
                        step_phase == p
                        or step_phase.startswith(p + ":")
                        or step_phase.startswith(p + " ")
                        or (
                            p.isdigit()
                            and (
                                step_phase == f"Phase {p}"
                                or step_phase.startswith(f"Phase {p}:")
                                or step_phase.startswith(f"Phase {p} ")
                            )
                        )
                    ):
                        sid = s.get("step_id")
                        if sid:
                            resolved.add(sid)
        return resolved if resolved else None

    def is_step_selected(self, step_dict: dict[str, Any]) -> bool:
        """Return True if this step should be executed given the current selection."""
        if self.selected_step_ids is None:
            return True
        return step_dict.get("step_id") in self.selected_step_ids

    def get_hitl_config(self, step_dict: dict[str, Any]) -> HITLStepConfig | None:
        """
        Extract HITL configuration from a step's agent_metadata.runtime.http_config.hitl.
        Returns None if the step has no HITL config or requires_approval=False.
        """
        agent_meta = step_dict.get("agent_metadata") or {}
        
        # Extract from runtime.http_config (new schema)
        runtime = agent_meta.get("runtime") or {}
        http_config = runtime.get("http_config") or {}
        hitl_raw = http_config.get("hitl")
        
        # Fallback to legacy configJson for backward compatibility
        if not hitl_raw:
            config_json = agent_meta.get("configJson") or agent_meta.get("config") or {}
            if isinstance(config_json, str):
                import json as _json
                try:
                    config_json = _json.loads(config_json)
                except Exception:
                    config_json = {}
            hitl_raw = config_json.get("hitl")
        
        if not hitl_raw or not hitl_raw.get("requires_approval"):
            return None
        try:
            return HITLStepConfig(**hitl_raw)
        except Exception as exc:
            workflow.logger.warning(
                f"Invalid HITL config for step {step_dict.get('step_id')}: {exc}"
            )
            return None

    async def wait_for_selection(self, steps: list[dict[str, Any]]) -> None:
        """
        Emit EXECUTION_AWAITING_SELECTION and wait indefinitely for the human to
        send a step_selection_signal.
        """
        self.all_steps = steps

        phase_map: dict[str, list[dict[str, str]]] = {}
        for s in steps:
            phase = s.get("phase") or "Unassigned"
            phase_map.setdefault(phase, []).append(
                {"id": s.get("step_id", ""), "name": s.get("name", "")}
            )
        phases_summary = [{"name": p, "steps": ss} for p, ss in phase_map.items()]

        self._emit_event(
            StepEvent(
                type=StepEventType.EXECUTION_AWAITING_SELECTION,
                message="Waiting for step selection — send step_selection_signal to continue",
                hitl_context={"phases": phases_summary},
            )
        )

        self.awaiting_selection = True
        try:
            await workflow.wait_condition(lambda: self.selection_received)
            workflow.logger.info(
                f"Step selection received — selected_step_ids={self.selected_step_ids}"
            )
        finally:
            self.awaiting_selection = False

    async def wait_for_step_approval(
        self, step_dict: dict[str, Any], mode: str
    ) -> HITLDecision:
        """
        Pause the workflow and wait for a human to send a step_approval_signal.

        Emits STEP_AWAITING_APPROVAL so Canvas can render the approval UI.
        On timeout, returns a HITLDecision(decision='timeout') and continues.
        """
        hitl = self.get_hitl_config(step_dict)
        step_id = step_dict.get("step_id", "unknown")
        step_name = step_dict.get("name", "Unknown Step")
        timeout_hours = hitl.approval_timeout_hours if hitl else 24

        self.awaiting_approval_for = step_id
        self._emit_event(
            StepEvent(
                type=StepEventType.STEP_AWAITING_APPROVAL,
                step=NormalizedStep.model_validate(step_dict),
                message=f"Awaiting human {mode}-execution approval for: {step_name}",
                hitl_context={
                    "approval_mode": mode,
                    "prompt": hitl.prompt if hitl else None,
                    "timeout_hours": timeout_hours,
                },
            )
        )

        try:
            await workflow.wait_condition(
                lambda: step_id in self.pending_approvals,
                timeout=timedelta(hours=timeout_hours),
            )
            decision = self.pending_approvals[step_id]
            workflow.logger.info(
                f"Approval received for step {step_id} ({mode}): {decision.decision}"
            )
        except TimeoutError:
            decision = HITLDecision(
                step_id=step_id,
                decision="timeout",
                timestamp=workflow.now(),
                comment=f"No human response within {timeout_hours}h — auto-rejected, continuing",
            )
            self.awaiting_approval_for = None
            workflow.logger.warning(
                f"Approval timeout for step {step_id} ({mode}) after {timeout_hours}h — continuing"
            )

        return decision

    def handle_selection_signal(self, selection: dict[str, Any]) -> None:
        """Process an incoming step_selection_signal payload."""
        phases = selection.get("phases") or []
        step_ids = selection.get("step_ids") or []

        raw_selected = self.resolve_selection(self.all_steps, phases, step_ids)

        if raw_selected is not None:
            dag = build_execution_dag(self.all_steps)
            expanded, auto_added = expand_selection_with_deps(
                dag, raw_selected, self.all_steps
            )
            if auto_added:
                self._emit_event(
                    StepEvent(
                        type=StepEventType.EXECUTION_AWAITING_SELECTION,
                        message=(
                            f"⚠️ Auto-added missing dependency steps: {auto_added}. "
                            "Execution will include these to maintain a valid DAG."
                        ),
                        hitl_context={"auto_added_deps": auto_added},
                    )
                )
                workflow.logger.info(
                    f"step_selection_signal: auto-expanded with deps {auto_added}"
                )
            self.selected_step_ids = expanded
        else:
            self.selected_step_ids = None

        self.selection_received = True
        workflow.logger.info(
            f"Step selection signal received: phases={phases}, step_ids={step_ids}, "
            f"resolved={self.selected_step_ids}"
        )

    def handle_approval_signal(self, decision: dict[str, Any]) -> None:
        """Process an incoming step_approval_signal payload."""
        step_id = decision.get("step_id", "")
        if not step_id:
            workflow.logger.warning(
                "step_approval_signal received without step_id — ignoring"
            )
            return

        self.pending_approvals[step_id] = HITLDecision(
            step_id=step_id,
            decision=decision.get("decision", "rejected"),
            approved_by=decision.get("approved_by"),
            comment=decision.get("comment"),
            timestamp=workflow.now(),
        )
        self.awaiting_approval_for = None
        workflow.logger.info(
            f"Step approval signal received: step_id={step_id}, "
            f"decision={decision.get('decision')}"
        )
