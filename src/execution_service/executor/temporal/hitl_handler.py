"""
Human-in-the-Loop (HITL) handler for journey execution workflow.

Encapsulates HITL state management, step selection resolution, and
approval gate logic. Extracted from JourneyExecutionWorkflow for SRP.
"""

import json

from datetime import timedelta
from typing import Any

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from execution_service.executor.models import (
        HITLDecision,
        HITLStepConfig,
        NormalizedStep,
        StepEvent,
        StepEventType,
    )
    from execution_service.executor.temporal.dag_utils import (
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

    @staticmethod
    def build_tool_hitl_key(
        step_id: str,
        tool_name: str,
        scenario: str,
        tool_index: int | None = None,
    ) -> str:
        """Build a stable key for a specific tool-level HITL pause."""
        return json.dumps(
            [step_id, tool_name, tool_index, scenario],
            separators=(",", ":"),
            ensure_ascii=False,
        )

    def resolve_selection(
        self,
        steps: list[dict[str, Any]],
        phases: list[str],
        step_ids: list[str],
    ) -> set[str] | None:
        """
        Resolve a {phases, step_ids} selection payload into a concrete set of
        step_id strings.  Returns None (meaning "run all") when both lists are
        empty.  Returns an empty set when filters were provided but nothing matched.
        """
        # If no filter was provided at all, run everything
        if not phases and not step_ids:
            return None

        resolved: set[str] = set(step_ids)
        phases_normalized = [str(p).strip().lower() for p in phases]
        if phases_normalized:
            workflow.logger.info(
                f"[HITL] Phase filter: {phases_normalized}, "
                f"available phases: {[s.get('phase') for s in steps]}"
            )
            for s in steps:
                step_phase = (s.get("phase") or "").strip().lower()
                for p in phases_normalized:
                    if (
                        step_phase == p
                        or step_phase.startswith(p + ":")
                        or step_phase.startswith(p + " ")
                        or p in step_phase
                        or (
                            p.isdigit()
                            and (
                                step_phase == f"phase {p}"
                                or step_phase.startswith(f"phase {p}:")
                                or step_phase.startswith(f"phase {p} ")
                            )
                        )
                    ):
                        sid = s.get("step_id")
                        if sid:
                            resolved.add(sid)
        workflow.logger.info(f"[HITL] Resolved selection: {resolved}")
        return resolved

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

    # ------------------------------------------------------------------
    # Tool-level HITL (list_selection, missing_input, file_upload,
    # conversational, approval, tool_failure)
    # ------------------------------------------------------------------

    # Pending tool HITL responses keyed by "{step_id}:{tool_name}"
    # Set once by handle_tool_hitl_signal(), consumed by wait_for_tool_hitl().
    @property
    def _pending_tool_responses(self) -> dict[str, dict[str, Any]]:
        if not hasattr(self, "_tool_responses"):
            self._tool_responses: dict[str, dict[str, Any]] = {}
        return self._tool_responses

    # Whether a tool HITL pause is currently active (for get_status reporting)
    @property
    def awaiting_tool_hitl_for(self) -> str | None:
        if not hasattr(self, "_awaiting_tool_hitl_for"):
            self._awaiting_tool_hitl_for: str | None = None
        return self._awaiting_tool_hitl_for

    @awaiting_tool_hitl_for.setter
    def awaiting_tool_hitl_for(self, value: str | None) -> None:
        self._awaiting_tool_hitl_for = value

    async def wait_for_tool_hitl(
        self,
        step_id: str,
        tool_name: str,
        scenario: str,
        tool_index: int | None = None,
        timeout_hours: float = 1.0,
    ) -> dict[str, Any] | None:
        """
        Pause the workflow activity and wait for a hitl_tool_response_signal.

        Returns the response payload dict provided by the human, or None on
        timeout (caller should apply the default/skip behaviour for the scenario).

        The activity that triggers this pause must relay the HITL event via
        the workflow's _emit_event path before calling this method.
        """
        key = self.build_tool_hitl_key(step_id, tool_name, scenario, tool_index)
        self.awaiting_tool_hitl_for = key

        workflow.logger.info(
            f"[HITL-TOOL] Waiting for tool response: key={key}, scenario={scenario}, "
            f"timeout={timeout_hours}h"
        )

        try:
            await workflow.wait_condition(
                lambda: key in self._pending_tool_responses,
                timeout=timedelta(hours=timeout_hours),
            )
            response = self._pending_tool_responses.pop(key)
            workflow.logger.info(
                f"[HITL-TOOL] Response received for {key}: "
                f"decision={response.get('decision')}"
            )
            return response
        except TimeoutError:
            workflow.logger.warning(
                f"[HITL-TOOL] Timeout waiting for tool response: key={key} — "
                "continuing with default behaviour"
            )
            return None
        finally:
            self.awaiting_tool_hitl_for = None

    def handle_tool_hitl_signal(self, payload: dict[str, Any]) -> None:
        """
        Process an incoming hitl_tool_response_signal.

        Expected payload keys:
            step_id   – step that is paused
            tool_name – tool that triggered the HITL
            + all HITLToolResponse fields (decision, selected_value, etc.)
        """
        step_id = payload.get("step_id", "")
        tool_name = payload.get("tool_name", "")
        scenario = payload.get("scenario", "")

        # If tool_name is missing but we are currently awaiting a tool HITL
        # for the same step_id/scenario, infer tool_name from the awaiting key.
        if step_id and not tool_name and self.awaiting_tool_hitl_for:
            try:
                (
                    awaiting_step_id,
                    awaiting_tool_name,
                    _awaiting_tool_index,
                    awaiting_scenario,
                ) = json.loads(self.awaiting_tool_hitl_for)
            except Exception:
                awaiting_step_id = awaiting_tool_name = awaiting_scenario = None
                _awaiting_tool_index = None

            if (
                awaiting_step_id == step_id
                and (not scenario or awaiting_scenario == scenario)
            ):
                tool_name = awaiting_tool_name or ""
                if not scenario:
                    scenario = awaiting_scenario or ""
                payload["tool_name"] = tool_name
                payload["scenario"] = scenario
                workflow.logger.info(
                    f"[HITL-TOOL] Inferred tool_name='{tool_name}' from awaiting state "
                    f"for step_id={step_id}, scenario={scenario}"
                )

        if not step_id or not tool_name:
            workflow.logger.warning(
                "hitl_tool_response_signal received without step_id/tool_name — ignoring"
            )
            return

        tool_index = payload.get("tool_index")
        key = self.build_tool_hitl_key(step_id, tool_name, scenario, tool_index)

        if tool_index is None and self.awaiting_tool_hitl_for:
            try:
                (
                    awaiting_step_id,
                    awaiting_tool_name,
                    awaiting_tool_index,
                    awaiting_scenario,
                ) = json.loads(self.awaiting_tool_hitl_for)
            except Exception:
                awaiting_step_id = awaiting_tool_name = awaiting_scenario = None
                awaiting_tool_index = None
            if (
                awaiting_step_id == step_id
                and awaiting_tool_name == tool_name
                and awaiting_scenario == scenario
                and awaiting_tool_index is not None
            ):
                key = self.awaiting_tool_hitl_for

        self._pending_tool_responses[key] = payload
        workflow.logger.info(
            f"[HITL-TOOL] Signal stored for {key}: "
            f"scenario={payload.get('scenario')}, decision={payload.get('decision')}"
        )
