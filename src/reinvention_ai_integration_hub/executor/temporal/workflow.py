"""
Temporal Workflow for Journey Execution

This workflow orchestrates parallel step execution with Temporal's
durable execution guarantees:
- Configurable concurrency limiting (max N steps in parallel)
- Per-step activity_id for clear Temporal UI labelling
- Automatic retry policies per activity
- Durable execution history (survives process crashes)
- Query handlers for real-time SSE event polling
- Configurable timeouts per step
"""

import asyncio
import os
import re
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError

# Maximum concurrent activities (configurable via env var)
# Default to 1 (sequential) because agent backend cannot handle concurrency
MAX_CONCURRENT_ACTIVITIES = int(os.getenv("EXECUTOR_MAX_CONCURRENT_ACTIVITIES", "1"))

# Activities are imported for type reference only in workflow code.
# Temporal sandboxes workflows - all I/O must go through activities.
with workflow.unsafe.imports_passed_through():
    from executor.models import (
        ExecutionStatus,
        NormalizedStep,
        StepEvent,
        StepEventType,
        StepResult,
    )
    from executor.temporal.activities import resolve_and_execute_step
    from executor.temporal.dag_utils import (
        build_execution_dag,
        detect_dag_cycle,
        expand_selection_with_deps,
    )
    from executor.temporal.hitl_handler import HITLHandler

    # Expose tool-level HITL event type names for convenient access in workflow code
    _TOOL_HITL_AWAITING_TYPES = {
        StepEventType.TOOL_AWAITING_LIST_SELECTION,
        StepEventType.TOOL_AWAITING_MISSING_INPUT,
        StepEventType.TOOL_AWAITING_FILE_UPLOAD,
        StepEventType.TOOL_AWAITING_CONVERSATIONAL,
        StepEventType.TOOL_AWAITING_APPROVAL,
        StepEventType.TOOL_AWAITING_FAILURE_ACTION,
    }


def _sanitize_activity_id(step_dict: dict[str, Any]) -> str:
    """
    Build a human-readable activity_id from the step payload.

    Temporal requires activity_id to be unique within a workflow execution
    and to contain only alphanumerics, hyphens, and underscores.

    Examples:
        "Step: 1" + "Legacy Assessment" → "step-1_Legacy-Assessment"
    """
    raw_name = step_dict.get("name", "step")
    raw_id = step_dict.get("step_id", step_dict.get("step_number", "unknown"))

    # Normalise step_id: "Step: 3" → "step-3"
    num_match = re.search(r"(\d+)", str(raw_id))
    step_tag = f"step-{num_match.group(1)}" if num_match else str(raw_id)

    # Sanitise step name: keep alphanumerics, hyphens, underscores, spaces → hyphens
    safe_name = re.sub(r"[^a-zA-Z0-9_\- ]", "", raw_name).strip()
    safe_name = re.sub(r"\s+", "-", safe_name)[:60]  # cap length

    return f"{step_tag}_{safe_name}"


@workflow.defn
class JourneyExecutionWorkflow:
    """
    Durable parallel execution workflow for journey plans with concurrency limiting.

    Steps are launched concurrently but throttled to MAX_CONCURRENT_ACTIVITIES
    (default: 1) to prevent overwhelming downstream services.

    Each activity appears in the Temporal UI with a descriptive name
    derived from the step payload (e.g. "step-1_Legacy-Assessment").
    """

    def __init__(self) -> None:
        """Initialize workflow state for query handlers."""
        self._events: list[dict[str, Any]] = []
        self._status: str = "pending"
        self._current_step: str | None = None
        self._steps_completed: int = 0
        self._steps_failed: int = 0
        self._steps_skipped: int = 0
        self._total_steps: int = 0
        self._abort_flag: bool = False
        # ── HITL (delegated) ────────────────────────────────────────────────
        self._hitl = HITLHandler(emit_event_fn=self._emit_event)
        # ── DAG execution state ─────────────────────────────────────────────
        self._step_done_events: dict[str, asyncio.Event] = {}
        self._serial_lock: asyncio.Lock = asyncio.Lock()
        self._step_results: dict[str, str] = {}
        # Accumulated full step result dicts so later steps can use them
        # as previous_results context for LLM payload generation.
        self._step_result_dicts: dict[str, dict[str, Any]] = {}
        self._step_tool_result_checkpoints: dict[str, list[dict[str, Any]]] = {}

    @workflow.run
    async def run(
        self,
        plan_dict: dict[str, Any],
        tenant_id: str,
        execution_id: str,
        initial_step_selection: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Execute a normalized plan with throttled parallel Temporal activities.

        Steps are launched concurrently but limited to MAX_CONCURRENT_ACTIVITIES
        running simultaneously. This prevents overwhelming the agent backend.

        Args:
            plan_dict: Serialized NormalizedPlan as dict
            tenant_id: Tenant ID for isolation
            execution_id: Execution ID for tracking
            initial_step_selection: Optional phase/step filter extracted from the
                execution command itself (e.g. "execute only phase 2").  NLP is
                applied in the service layer before the workflow starts — no form
                or pause required.  Format: {"phases": [...], "step_ids": [...]}.
                None or empty → run all steps.

        Returns:
            Serialized ExecutionResult as dict
        """
        steps = plan_dict.get("steps", [])
        strategy = plan_dict.get("strategy")
        model = plan_dict.get("model")
        self._total_steps = len(steps)
        self._status = "running"
        # Store for signal handler resolution (mid-run signals still supported)
        self._hitl.all_steps = steps

        max_concurrent = MAX_CONCURRENT_ACTIVITIES

        workflow.logger.info(
            f"Starting journey execution: {execution_id}, "
            f"tenant: {tenant_id}, steps: {len(steps)}, strategy: {strategy}, "
            f"max_concurrent: {max_concurrent}"
        )

        # ── Interactive step selection (future / scaffolded) ─────────────────
        # _wait_for_selection() is intentionally NOT called here yet.
        # The full interactive path — emitting EXECUTION_AWAITING_SELECTION,
        # pausing on workflow.wait_condition(), and resuming via
        # step_selection_signal — is scaffolded for a future form-driven or
        # mid-run HITL selection flow (e.g. Canvas renders a phase-picker before
        # execution begins and the user explicitly chooses which phases to run).
        #
        # To activate it, replace the NLP block below with:
        #     await self._hitl.wait_for_selection(steps)
        #     steps = [s for s in steps if self._hitl.is_step_selected(s)]
        #
        # Currently, selection is resolved synchronously from
        # initial_step_selection (NLP-extracted at service layer before the
        # workflow starts), so no pause or signal is needed.
        # ─────────────────────────────────────────────────────────────────────

        # ── Apply inline step-selection filter (NLP-driven, no pause) ─────────
        # Selection was resolved by the service layer from the user's execution
        # command (e.g. "run only phase 2") before starting the workflow.
        if initial_step_selection:
            self._hitl.selected_step_ids = self._hitl.resolve_selection(
                steps,
                phases=initial_step_selection.get("phases") or [],
                step_ids=initial_step_selection.get("step_ids") or [],
            )
        else:
            self._hitl.selected_step_ids = None  # run all

        steps = [s for s in steps if self._hitl.is_step_selected(s)]
        self._total_steps = len(steps)
        workflow.logger.info(
            f"After step selection: {len(steps)} steps will execute "
            f"(filter={self._hitl.selected_step_ids})"
        )

        # ── Initial selection dependency expansion ───────────────────────────
        # If the user selected a subset of steps, auto-add any transitive deps
        # they forgot to include (with a warning event so they can see what changed).
        if self._hitl.selected_step_ids is not None:
            # Build DAG from ALL steps (not the filtered list) so that deps
            # pointing outside the current selection are still visible.
            dag_for_expand = build_execution_dag(self._hitl.all_steps)
            expanded, auto_added = expand_selection_with_deps(
                dag_for_expand, self._hitl.selected_step_ids, steps
            )
            if auto_added:
                self._hitl.selected_step_ids = expanded
                steps = [s for s in self._hitl.all_steps if self._hitl.is_step_selected(s)]
                self._total_steps = len(steps)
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
                workflow.logger.info(f"Auto-expanded selection with deps: {auto_added}")

        # ── DAG cycle detection ──────────────────────────────────────────────
        dag = build_execution_dag(steps)
        cycle_ids = detect_dag_cycle(dag)
        if cycle_ids:
            err_msg = (
                f"Circular dependency detected in execution plan — "
                f"cycle participants: {cycle_ids}. "
                "Fix the plan so no step transitively depends on itself."
            )
            self._status = "failed"  # ensure stream_helper terminates
            self._emit_event(
                StepEvent(
                    type=StepEventType.EXECUTION_FAILED,
                    message=err_msg,
                    execution_summary={
                        "steps_completed": 0,
                        "steps_failed": 0,
                        "steps_skipped": len(steps),
                        "total_steps": len(steps),
                    },
                )
            )
            raise ApplicationError(
                err_msg,
                non_retryable=True,
                type="DAGCycleError",
            )

        # Initialise per-step done-events for dependency waiting
        self._step_done_events = {s.get("step_id", ""): asyncio.Event() for s in steps}

        # Emit execution start event
        self._emit_event(
            StepEvent(
                type=StepEventType.EXECUTION_START,
                message=f"Starting execution of {len(steps)} steps (max {max_concurrent} concurrent)",
                total_steps=len(steps),
                workflow_id=workflow.info().workflow_id,
            )
        )

        workflow_start = workflow.now()

        try:
            # ── Launch all steps with concurrency limiting ────────────────
            async def execute_step_with_tracking(step_dict: dict[str, Any]):
                """Execute a single step and track events."""
                import json as _json

                step_id = step_dict.get("step_id", "unknown")
                step_name = step_dict.get("name", "Unnamed Step")
                self._current_step = step_id

                # Build previous_results from all completed steps so the
                # LLM payload analyzer can extract values from earlier steps.
                # Uses depends_on for ordering preference but includes ALL
                # completed results so transitive context is available.
                depends_on: list[str] = step_dict.get("depends_on") or []
                previous_results_for_step: list[dict[str, Any]] = []
                # First add direct dependencies (in declared order)
                for dep_id in depends_on:
                    if dep_id in self._step_result_dicts:
                        previous_results_for_step.append(self._step_result_dicts[dep_id])
                # Then add remaining completed steps (preserves broader context)
                for sid, sdict in self._step_result_dicts.items():
                    if sid not in depends_on:
                        previous_results_for_step.append(sdict)

                # Emit step started event
                self._emit_event(
                    StepEvent(
                        type=StepEventType.STEP_STARTED,
                        step=NormalizedStep.model_validate(step_dict),
                        message=f"Starting step: {step_name}",
                    )
                )

                # HITL loop: re-run the activity after each tool-level HITL pause
                # (at most 10 tool interactions per step to guard against loops)
                _max_hitl_rounds = 10
                _current_step_dict = dict(step_dict)
                for _hitl_round in range(_max_hitl_rounds):
                    try:
                        step_result = await workflow.execute_activity(
                            resolve_and_execute_step,
                            args=[_current_step_dict, tenant_id, execution_id, previous_results_for_step],
                            activity_id=_sanitize_activity_id(_current_step_dict),
                            # Covers 3 attempts × (agent call ≤ ~5 min) + backoff headroom.
                            start_to_close_timeout=timedelta(minutes=20),
                            heartbeat_timeout=timedelta(minutes=6),
                            retry_policy=RetryPolicy(
                                # 5s → 10s → 20s backoff — gives agent backend time to recover.
                                initial_interval=timedelta(seconds=5),
                                backoff_coefficient=2.0,
                                maximum_interval=timedelta(seconds=60),
                                maximum_attempts=3,  # 1 original + 2 retries
                                # Stop immediately for deterministic 4xx errors;
                                # only RetryableStepError (transient 5xx / network)
                                # will consume retry attempts.
                                non_retryable_error_types=["NonRetryableStepError", "HITLRequired"],
                            ),
                        )
                        # Activity completed successfully (or with a normal failure)
                        break

                    except (ActivityError, ApplicationError) as _act_err:
                        # Unwrap ActivityError → ApplicationError (Temporal wraps activity
                        # failures in ActivityError whose `cause` is the ApplicationError)
                        app_err = _act_err
                        if isinstance(_act_err, ActivityError) and isinstance(_act_err.cause, ApplicationError):
                            app_err = _act_err.cause

                        is_hitl_required = (
                            isinstance(app_err, ApplicationError) and app_err.type == "HITLRequired"
                        )

                        if is_hitl_required:
                            # ── HITL signal raised by _hitl_pause() in the activity ──
                            hitl_msg = str(app_err.message) or ""
                            hitl_ctx: dict = {}
                            if hitl_msg.startswith("HITL_REQUIRED:"):
                                try:
                                    hitl_ctx = _json.loads(hitl_msg[len("HITL_REQUIRED:"):])
                                except Exception:
                                    hitl_ctx = {"message": hitl_msg}
                            else:
                                hitl_ctx = {"message": hitl_msg}
                        else:
                            # ── Regular activity failure (e.g. NonRetryableStepError) ──
                            # Surface it as a tool_failure HITL so the user can decide to
                            # retry, skip, or abort — instead of crashing the workflow.
                            error_str = (
                                str(app_err.message)
                                if isinstance(app_err, ApplicationError)
                                else str(_act_err)
                            )
                            hitl_ctx = {
                                "scenario": "tool_failure",
                                "message": (
                                    f"Step '{step_name}' failed. "
                                    "Choose how to proceed: retry, skip, or abort."
                                ),
                                "tool_name": step_name,
                                "error": error_str,
                                "options": ["retry", "skip", "abort"],
                            }

                        tool_name = hitl_ctx.get("tool_name", step_name)
                        scenario = hitl_ctx.get("scenario", "tool_failure")
                        timeout_hours = hitl_ctx.get("timeout_hours", 1.0)

                        # Emit the HITL SSE event so the frontend renders the pause UI
                        event_type_map = {
                            "list_selection":  StepEventType.TOOL_AWAITING_LIST_SELECTION,
                            "missing_input":   StepEventType.TOOL_AWAITING_MISSING_INPUT,
                            "file_upload":     StepEventType.TOOL_AWAITING_FILE_UPLOAD,
                            "conversational":  StepEventType.TOOL_AWAITING_CONVERSATIONAL,
                            "approval":        StepEventType.TOOL_AWAITING_APPROVAL,
                            "tool_failure":    StepEventType.TOOL_AWAITING_FAILURE_ACTION,
                        }
                        sse_event_type = event_type_map.get(
                            scenario, StepEventType.TOOL_AWAITING_FAILURE_ACTION
                        )
                        self._emit_event(
                            StepEvent(
                                type=sse_event_type,
                                step=NormalizedStep.model_validate(_current_step_dict),
                                message=hitl_ctx.get("message", "Human input required."),
                                hitl_context=hitl_ctx,
                            )
                        )

                        # Wait for the hitl_tool_response_signal
                        response = await self._hitl.wait_for_tool_hitl(
                            step_id=step_id,
                            tool_name=tool_name,
                            scenario=scenario,
                            tool_index=hitl_ctx.get("tool_index"),
                            timeout_hours=timeout_hours,
                        )

                        if response is None:
                            # Timeout — decide based on scenario
                            workflow.logger.warning(
                                f"[HITL-TOOL] Timeout waiting for human response "
                                f"for {step_id}/{tool_name} ({scenario}) — applying default action"
                            )
                            if scenario not in ("approval", "file_upload", "tool_failure"):
                                # Non-blocking scenarios: inject empty response and retry
                                _current_step_dict = dict(_current_step_dict)
                                _current_step_dict["_hitl_response"] = {}
                                _current_step_dict["_completed_tool_results"] = list(
                                    self._step_tool_result_checkpoints.get(step_id, [])
                                )
                                continue
                            if scenario == "tool_failure":
                                # Timeout on failure decision → abort the step
                                self._steps_failed += 1
                                self._abort_flag = True
                                timeout_fail = StepResult(
                                    step_id=step_id,
                                    status=ExecutionStatus.FAILED,
                                    output=None,
                                    error=f"HITL timeout: step '{step_name}' aborted (no response)",
                                    duration_ms=0,
                                ).model_dump(mode="json")
                                self._emit_event(
                                    StepEvent(
                                        type=StepEventType.STEP_FAILED,
                                        step=NormalizedStep.model_validate(_current_step_dict),
                                        message=f"Step aborted (HITL timeout): {step_name}",
                                    )
                                )
                                return timeout_fail
                            # approval / file_upload timeout → skip the step
                            self._steps_skipped += 1
                            skip_result = StepResult(
                                step_id=step_id,
                                status=ExecutionStatus.SKIPPED,
                                duration_ms=0,
                                metadata={"skipped_reason": f"hitl_timeout_{scenario}"},
                            ).model_dump(mode="json")
                            self._emit_event(
                                StepEvent(
                                    type=StepEventType.STEP_SKIPPED,
                                    step=NormalizedStep.model_validate(_current_step_dict),
                                    message=f"Skipped (HITL timeout for {scenario}): {step_name}",
                                )
                            )
                            return skip_result

                        # ── Response received — handle decision ──────────────
                        decision = (
                            response.get("decision")
                            if isinstance(response, dict)
                            else getattr(response, "decision", None)
                        )

                        if scenario == "tool_failure" and decision == "abort":
                            # User chose to abort this step entirely
                            self._steps_failed += 1
                            self._abort_flag = True
                            abort_result = StepResult(
                                step_id=step_id,
                                status=ExecutionStatus.FAILED,
                                output=None,
                                error=f"Step '{step_name}' aborted by user via HITL",
                                duration_ms=0,
                            ).model_dump(mode="json")
                            self._emit_event(
                                StepEvent(
                                    type=StepEventType.STEP_FAILED,
                                    step=NormalizedStep.model_validate(_current_step_dict),
                                    message=f"Step aborted by user: {step_name}",
                                )
                            )
                            return abort_result

                        if scenario == "tool_failure" and decision == "skip":
                            # Inject skip so _hitl_pause() in the activity returns it
                            # and the tool chain continues past the failing tool.
                            _current_step_dict = dict(_current_step_dict)
                            _current_step_dict["_completed_tool_results"] = list(
                                self._step_tool_result_checkpoints.get(step_id, [])
                            )
                            _current_step_dict["_hitl_response"] = (
                                response if isinstance(response, dict)
                                else {
                                    "decision": "skip",
                                    "tool_name": tool_name,
                                    "tool_index": hitl_ctx.get("tool_index"),
                                    "scenario": scenario,
                                }
                            )
                            workflow.logger.info(
                                f"[HITL-TOOL] User chose 'skip' for '{tool_name}' "
                                f"in step {step_id} — re-running activity with skip injected"
                            )
                            continue

                        if scenario == "tool_failure" and decision == "retry":
                            # Re-run the activity from scratch — no injection needed
                            workflow.logger.info(
                                f"[HITL-TOOL] User chose 'retry' for '{tool_name}' "
                                f"in step {step_id} — re-running activity"
                            )
                            _current_step_dict = {
                                k: v for k, v in _current_step_dict.items()
                                if k not in {"_hitl_response", "_completed_tool_results"}
                            }
                            continue

                        if scenario == "tool_failure" and decision == "skill":
                            # User provided skill context — treat as skip for the failing
                            # tool and let the LLM fallback handle the step.
                            # "skill" is not a native retry/abort/skip, so inject it as
                            # a skip-equivalent so the chain can advance past the failing tool.
                            _current_step_dict = dict(_current_step_dict)
                            _current_step_dict["_completed_tool_results"] = list(
                                self._step_tool_result_checkpoints.get(step_id, [])
                            )
                            _current_step_dict["_hitl_response"] = (
                                response if isinstance(response, dict)
                                else {
                                    "decision": "skip",
                                    "tool_name": tool_name,
                                    "tool_index": hitl_ctx.get("tool_index"),
                                    "scenario": scenario,
                                }
                            )
                            workflow.logger.info(
                                f"[HITL-TOOL] User provided 'skill' response for '{tool_name}' "
                                f"in step {step_id} — injecting as skip to advance tool chain"
                            )
                            continue

                        # ── Pre-execution HITL (approval, missing_input, etc.) ─────────
                        # or tool_failure with unrecognised/missing decision → inject + retry
                        _current_step_dict = dict(_current_step_dict)
                        _current_step_dict["_completed_tool_results"] = list(
                            self._step_tool_result_checkpoints.get(step_id, [])
                        )
                        _current_step_dict["_hitl_response"] = (
                            response if isinstance(response, dict)
                            else {
                                "decision": decision,
                                "tool_name": tool_name,
                                "tool_index": hitl_ctx.get("tool_index"),
                                "scenario": scenario,
                            }
                        )
                        workflow.logger.info(
                            f"[HITL-TOOL] Re-running activity for step {step_id} "
                            f"with injected HITL response (scenario={scenario}, decision={decision})"
                        )
                        # Continue to next round of the HITL loop
                        continue

                # ------ end HITL loop for this step ------
                # Wrap outcome processing in try/except for unexpected failures
                try:
                    step_status = step_result.get("status", "failed")

                    if step_status == "success":
                        self._steps_completed += 1
                        self._step_tool_result_checkpoints.pop(step_dict.get("step_id", ""), None)

                        # Per-tool TOOL_RESULT events are now emitted in real-time
                        # via the tool_result_signal handler (activity signals the
                        # workflow after each tool).  No batch emission needed here.

                        self._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_COMPLETED,
                                step=NormalizedStep.model_validate(step_dict),
                                result=StepResult.model_validate(step_result),
                                message=f"Completed step: {step_name}",
                            )
                        )
                    else:
                        self._steps_failed += 1
                        self._abort_flag = True
                        self._step_tool_result_checkpoints.pop(step_dict.get("step_id", ""), None)
                        self._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_FAILED,
                                step=NormalizedStep.model_validate(step_dict),
                                result=StepResult.model_validate(step_result),
                                message=f"Step failed: {step_result.get('error', 'Unknown error')}",
                            )
                        )

                    return step_result

                except Exception as e:
                    # Activity failed after all retries (non-HITL error)
                    self._steps_failed += 1
                    self._abort_flag = True
                    error_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.FAILED,
                        output=None,
                        error=str(e),
                        duration_ms=0,
                        agent_used=step_dict.get("matched_agent_id"),
                        metadata={"error_type": type(e).__name__},
                    )

                    self._emit_event(
                        StepEvent(
                            type=StepEventType.STEP_FAILED,
                            step=NormalizedStep.model_validate(step_dict),
                            result=error_result,
                            message=f"Step failed after retries: {e}",
                        )
                    )

                    workflow.logger.error(f"Step {step_id} failed after all retries: {e}")

                    return error_result.model_dump(mode="json")

            # Create tasks for all steps
            tasks = []
            semaphore = asyncio.Semaphore(max_concurrent)

            async def throttled_execute(step_dict: dict[str, Any]):
                """
                Execute one step with DAG-aware dependency waiting,
                concurrency throttling, and HITL gate support.

                Execution order:
                  1. Wait for all declared deps to reach a terminal state.
                  2. If any dep failed/skipped → skip self immediately.
                  3. Check abort flag (from unrelated failures).
                  4. HITL pre-approval gate (if configured).
                  5. Acquire serial lock if isParallelizable=False (serialises
                     non-parallel steps among themselves; other chains proceed).
                  6. Acquire concurrency semaphore slot.
                  7. Execute the step activity.
                  8. Release semaphore + serial lock (if held).
                  9. HITL post-review gate (if configured).
                 10. Set this step's done-event so downstream deps can unblock.
                """
                step_id = step_dict.get("step_id", "unknown")
                step_name = step_dict.get("name", "Unnamed Step")
                is_parallelizable = step_dict.get("is_parallelizable", True)
                depends_on: list[str] = step_dict.get("depends_on") or []

                def _mark_done(status: str) -> None:
                    """Record final status and release the done-event."""
                    self._step_results[step_id] = status
                    ev = self._step_done_events.get(step_id)
                    if ev:
                        ev.set()

                # ── 1. Wait for declared dependencies ────────────────────────
                for dep_id in depends_on:
                    dep_event = self._step_done_events.get(dep_id)
                    if dep_event:
                        await dep_event.wait()
                    # If dep is not in the execution set we just continue
                    # (it was filtered out by initial selection or doesn't exist).

                # ── 2. Cascade-skip if any dep failed or was skipped ──────────
                failed_deps = [
                    d for d in depends_on if self._step_results.get(d) in ("failed", "skipped")
                ]
                if failed_deps:
                    self._steps_skipped += 1
                    skip_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.SKIPPED,
                        duration_ms=0,
                        metadata={
                            "skipped_reason": "dependency_failed",
                            "failed_deps": failed_deps,
                        },
                    ).model_dump(mode="json")
                    self._emit_event(
                        StepEvent(
                            type=StepEventType.STEP_SKIPPED,
                            step=NormalizedStep.model_validate(step_dict),
                            message=(
                                f"Skipped — dependency step(s) did not succeed: {failed_deps}"
                            ),
                        )
                    )
                    workflow.logger.info(
                        f"Cascade-skipped {step_id}: deps {failed_deps} failed/skipped"
                    )
                    _mark_done("skipped")
                    return skip_result

                # ── 3. Fail-fast: skip if unrelated step already failed ────────
                if self._abort_flag:
                    self._steps_skipped += 1
                    self._emit_event(
                        StepEvent(
                            type=StepEventType.STEP_SKIPPED,
                            step=NormalizedStep.model_validate(step_dict),
                            message=f"Skipped (earlier step failed): {step_name}",
                        )
                    )
                    workflow.logger.info(f"Skipped step (abort flag set): {step_id} ({step_name})")
                    skip_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.SKIPPED,
                        duration_ms=0,
                        metadata={"skipped_reason": "earlier_step_failed"},
                    ).model_dump(mode="json")
                    _mark_done("skipped")
                    return skip_result

                # ── 4. HITL pre-execution approval gate ───────────────────────
                hitl = self._hitl.get_hitl_config(step_dict)
                if hitl and hitl.approval_mode == "pre":
                    decision = await self._hitl.wait_for_step_approval(step_dict, "pre")
                    if decision.decision != "approved":
                        self._steps_skipped += 1
                        self._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_SKIPPED,
                                step=NormalizedStep.model_validate(step_dict),
                                message=f"Skipped (pre-approval {decision.decision}): {step_name}",
                            )
                        )
                        workflow.logger.info(
                            f"Step {step_id} skipped after pre-approval '{decision.decision}'"
                        )
                        skip_result = StepResult(
                            step_id=step_id,
                            status=ExecutionStatus.SKIPPED,
                            duration_ms=0,
                            metadata={"skipped_reason": f"pre_approval_{decision.decision}"},
                        ).model_dump(mode="json")
                        _mark_done("skipped")
                        return skip_result

                # ── 5+6. Acquire locks then execute ───────────────────────────
                # Non-parallelizable steps take the serial lock first so at most
                # one of them runs at a time.  Parallelizable steps skip the lock.
                result: dict[str, Any]
                if not is_parallelizable:
                    async with self._serial_lock:
                        workflow.logger.info(
                            f"Serial lock acquired for non-parallelizable step: {step_id}"
                        )
                        async with semaphore:
                            result = await execute_step_with_tracking(step_dict)
                else:
                    async with semaphore:
                        workflow.logger.info(f"Acquiring slot to execute: {step_id} ({step_name})")
                        result = await execute_step_with_tracking(step_dict)
                        workflow.logger.info(f"Released slot for: {step_id}")

                # ── 7. Record outcome and release done-event ──────────────────
                result_status = result.get("status") if isinstance(result, dict) else "unknown"
                # Store full result dict so downstream steps can use it as
                # previous_results context for LLM payload generation.
                if isinstance(result, dict) and result_status == "success":
                    self._step_result_dicts[step_id] = result
                _mark_done(result_status if result_status in ("success", "failed") else "failed")

                # ── 8. HITL post-execution review gate ────────────────────────
                if hitl and hitl.approval_mode == "post":
                    if result_status == "success":
                        decision = await self._hitl.wait_for_step_approval(step_dict, "post")
                        if decision.decision == "rejected":
                            # Soft failure: mark rejected but do NOT set _abort_flag
                            self._steps_failed += 1
                            self._steps_completed = max(0, self._steps_completed - 1)
                            self._emit_event(
                                StepEvent(
                                    type=StepEventType.STEP_FAILED,
                                    step=NormalizedStep.model_validate(step_dict),
                                    message=(
                                        f"Rejected by human reviewer: "
                                        f"{decision.comment or 'No comment'}"
                                    ),
                                )
                            )
                            if isinstance(result, dict):
                                result["status"] = "failed"
                                result["error"] = (
                                    f"Human reviewer rejected: {decision.comment or 'No comment'}"
                                )
                            workflow.logger.info(f"Step {step_id} output rejected by reviewer")
                            # Update cached result status after post-rejection
                            self._step_results[step_id] = "failed"

                return result

            for step_dict in steps:
                task = asyncio.create_task(throttled_execute(step_dict))
                tasks.append(task)

            # Wait for all steps to complete
            results = await asyncio.gather(*tasks, return_exceptions=False)

            # ── Calculate final stats ──────────────────────────────────────
            workflow_end = workflow.now()
            total_duration_ms = int((workflow_end - workflow_start).total_seconds() * 1000)

            # Determine overall status
            if self._steps_failed > 0:
                overall_status = "failed"
                error_msg = f"{self._steps_failed} step(s) failed"
            else:
                overall_status = "success"
                error_msg = None

            self._status = overall_status
            self._current_step = None

            execution_result = {
                "status": overall_status,
                "steps": list(results),
                "total_duration_ms": total_duration_ms,
                "steps_completed": self._steps_completed,
                "steps_failed": self._steps_failed,
                "steps_skipped": self._steps_skipped,
                "error": error_msg,
                "metadata": {
                    "executor_backend": "temporal",
                    "execution_mode": "dag_ordered",
                    "max_concurrent_activities": max_concurrent,
                    "strategy": strategy,
                    "model": model,
                    "tenant_id": tenant_id,
                    "execution_id": execution_id,
                },
            }

            # Emit completion event (carries execution_summary for SSE journey_run_completed)
            self._emit_event(
                StepEvent(
                    type=(
                        StepEventType.EXECUTION_COMPLETE
                        if overall_status == "success"
                        else StepEventType.EXECUTION_FAILED
                    ),
                    message=f"Execution {'completed successfully' if overall_status == 'success' else 'failed'}",
                    execution_summary={
                        "steps_completed": self._steps_completed,
                        "steps_failed": self._steps_failed,
                        "steps_skipped": self._steps_skipped,
                        "total_steps": self._total_steps,
                    },
                )
            )

            workflow.logger.info(
                f"Journey execution {execution_id} finished: {overall_status}, "
                f"completed={self._steps_completed}, failed={self._steps_failed}, "
                f"duration={total_duration_ms}ms"
            )

            if overall_status == "failed":
                raise ApplicationError(
                    f"Journey execution failed: {error_msg} — "
                    f"{self._steps_failed} step(s) failed, "
                    f"{self._steps_completed} completed successfully. "
                    f"See workflow event history for per-step details.",
                    non_retryable=True,
                    type="JourneyExecutionFailed",
                )

            return execution_result

        except Exception as e:
            self._status = "failed"
            workflow.logger.error(f"Journey execution {execution_id} crashed: {e}")

            self._emit_event(
                StepEvent(
                    type=StepEventType.EXECUTION_FAILED,
                    message=f"Execution crashed: {e}",
                    execution_summary={
                        "steps_completed": self._steps_completed,
                        "steps_failed": self._steps_failed,
                        "steps_skipped": self._steps_skipped,
                        "total_steps": self._total_steps,
                    },
                )
            )

            raise

    # ── HITL Signal Handlers ───────────────────────────────────────────────

    @workflow.signal
    async def step_selection_signal(self, selection: dict[str, Any]) -> None:
        """Signal: restrict which phases/steps should execute in this run."""
        self._hitl.handle_selection_signal(selection)

    @workflow.signal
    async def step_approval_signal(self, decision: dict[str, Any]) -> None:
        """Signal: approve or reject a paused step."""
        self._hitl.handle_approval_signal(decision)

    @workflow.signal
    async def hitl_tool_response_signal(self, payload: dict[str, Any]) -> None:
        """
        Signal: human response to a tool-level HITL pause.

        Payload mirrors HITLToolResponse fields:
            step_id, tool_name, scenario, decision,
            selected_value, provided_inputs, file_content,
            file_name, content_type, user_message, comment
        """
        self._hitl.handle_tool_hitl_signal(payload)

    @workflow.signal
    async def tool_result_signal(self, tool_result: dict[str, Any]) -> None:
        """
        Signal: real-time per-tool result from within the running activity.

        Sent by the activity after each MCP tool completes so the UI receives
        a TOOL_RESULT SSE event immediately — before the full step finishes.
        The activity captures its own workflow_id/run_id via activity.info()
        and signals back here for each tool in a multi-tool chain.
        """
        self._emit_event(
            StepEvent(
                type=StepEventType.TOOL_RESULT,
                message=(
                    f"Tool {tool_result.get('tool_index', 0) + 1}/"
                    f"{tool_result.get('total_tools', 1)}: "
                    f"{tool_result.get('tool_name', '')}"
                ),
                hitl_context=tool_result,
            )
        )
        step_id = tool_result.get("step_id")
        tool_index = tool_result.get("tool_index")
        if step_id and isinstance(tool_index, int):
            checkpoints = self._step_tool_result_checkpoints.setdefault(step_id, [])
            checkpoints = [entry for entry in checkpoints if entry.get("tool_index") != tool_index]
            checkpoints.append(tool_result)
            checkpoints.sort(key=lambda entry: entry.get("tool_index", -1))
            self._step_tool_result_checkpoints[step_id] = checkpoints

    @workflow.query
    def get_events(self) -> list[dict[str, Any]]:
        """
        Query handler: return all accumulated step events.

        The SSE stream helper polls this query every 2s to get new events
        and convert them to Server-Sent Events for the client.
        """
        return list(self._events)

    @workflow.query
    def get_status(self) -> dict[str, Any]:
        """
        Query handler: return current execution status.

        Used by the SSE stream helper to detect workflow completion.
        """
        return {
            "status": self._status,
            "current_step": self._current_step,
            "steps_completed": self._steps_completed,
            "steps_failed": self._steps_failed,
            "steps_skipped": self._steps_skipped,
            "total_steps": self._total_steps,
            # HITL state (used by intent detectors in execution_orchestrator)
            "awaiting_selection": self._hitl.awaiting_selection,
            "awaiting_approval_for": self._hitl.awaiting_approval_for,
            "awaiting_tool_hitl_for": self._hitl.awaiting_tool_hitl_for,
        }

    @workflow.update
    def get_live_state(self) -> dict[str, Any]:
        """
        Update handler: return an atomic, strongly-consistent snapshot of
        current execution state and all events accumulated so far.

        Unlike @workflow.query (which is served from potentially-stale worker
        cache), @workflow.update runs inside the workflow event loop, giving
        a guaranteed-fresh read.  Canvas UI can call execute_update on the
        handle to get mid-execution results without polling.
        """
        return {
            "status": self._status,
            "current_step": self._current_step,
            "steps_completed": self._steps_completed,
            "steps_failed": self._steps_failed,
            "steps_skipped": self._steps_skipped,
            "total_steps": self._total_steps,
            "abort_flag": self._abort_flag,
            "events": list(self._events),
            # HITL state
            "awaiting_selection": self._hitl.awaiting_selection,
            "awaiting_approval_for": self._hitl.awaiting_approval_for,
        }

    # ── DAG Utility Methods (delegated to dag_utils module) ─────────────────

    @staticmethod
    def _build_execution_dag(steps):
        return build_execution_dag(steps)

    @staticmethod
    def _detect_dag_cycle(dag):
        return detect_dag_cycle(dag)

    @staticmethod
    def _expand_selection_with_deps(dag, selected_ids, all_steps):
        return expand_selection_with_deps(dag, selected_ids, all_steps)

    def _emit_event(self, event: StepEvent) -> None:
        """
        Serialize a StepEvent and record it for query-based retrieval.
        """
        serialized = event.model_dump(mode="json")
        # Override with workflow-safe (deterministic) time source
        serialized["timestamp"] = workflow.now().isoformat()
        serialized["event_index"] = len(self._events)
        self._events.append(serialized)
