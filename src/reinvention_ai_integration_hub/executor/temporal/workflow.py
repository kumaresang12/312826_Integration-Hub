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
from temporalio.exceptions import ApplicationError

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
        self._paused: bool = False
        # ── HITL (delegated) ────────────────────────────────────────────────
        self._hitl = HITLHandler(emit_event_fn=self._emit_event)
        # ── DAG execution state ─────────────────────────────────────────────
        self._step_done_events: dict[str, asyncio.Event] = {}
        self._serial_lock: asyncio.Lock = asyncio.Lock()
        self._step_results: dict[str, str] = {}

    @workflow.run
    async def run(
        self,
        plan_dict: dict[str, Any],
        tenant_id: str,
        execution_id: str,
        initial_step_selection: dict[str, Any] | None = None,
        prior_completed_ids: list[str] | None = None,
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
        #
        # workflow.patched("resolve_selection_v2") gates the normalized step-ID
        # matching introduced in HITLHandler.resolve_selection.  Old running
        # workflows replay with the legacy raw-set behavior so they produce the
        # same activity-scheduling order their history recorded.
        if initial_step_selection:
            if workflow.patched("resolve_selection_v2"):
                self._hitl.selected_step_ids = self._hitl.resolve_selection(
                    steps,
                    phases=initial_step_selection.get("phases") or [],
                    step_ids=initial_step_selection.get("step_ids") or [],
                )
            else:
                # Legacy path: add step_ids verbatim (no normalisation) then
                # match phases exactly — mirrors the old resolve_selection body.
                _raw_ids = initial_step_selection.get("step_ids") or []
                _raw_phases = [str(p) for p in (initial_step_selection.get("phases") or [])]
                _legacy: set[str] = set(_raw_ids)
                for _s in steps:
                    if _s.get("phase") in _raw_phases:
                        _sid = _s.get("step_id")
                        if _sid:
                            _legacy.add(_sid)
                self._hitl.selected_step_ids = _legacy if _legacy else None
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
            # Remember the original selection before expansion (for the dep message)
            _original_selected = set(self._hitl.selected_step_ids)
            expanded, auto_added = expand_selection_with_deps(
                dag_for_expand, self._hitl.selected_step_ids, steps
            )
            if auto_added:
                self._hitl.selected_step_ids = expanded
                steps = [s for s in self._hitl.all_steps if self._hitl.is_step_selected(s)]
                self._total_steps = len(steps)

                # Build name lookup for human-readable output
                _name_map = {
                    s.get("step_id", ""): s.get("name", s.get("step_id", ""))
                    for s in self._hitl.all_steps
                }
                # Build dep detail list: {step_id, name}
                _dep_details: list[dict] = [
                    {
                        "step_id": dep_sid,
                        "name": _name_map.get(dep_sid, dep_sid),
                    }
                    for dep_sid in auto_added
                ]

                _orig_names = [_name_map.get(s, s) for s in sorted(_original_selected)]
                _dep_names = [d["name"] for d in _dep_details]
                _orig_str = ", ".join(_orig_names)
                _dep_str = ", ".join(_dep_names)
                _count = len(auto_added)

                self._emit_event(
                    StepEvent(
                        type=StepEventType.EXECUTION_DEP_INFO,
                        message=(
                            f"**Dependency notice:** {_orig_str} "
                            f"{'depends' if len(_orig_names) == 1 else 'depend'} on "
                            f"{_dep_str}. "
                            f"Automatically including {_count} prerequisite "
                            f"{'step' if _count == 1 else 'steps'} to ensure execution succeeds."
                        ),
                        hitl_context={
                            "requested_steps": sorted(_original_selected),
                            "auto_added_deps": _dep_details,
                        },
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
                workflow_id=execution_id,
            )
        )

        workflow_start = workflow.now()

        try:
            # ── Launch all steps with concurrency limiting ────────────────
            async def execute_step_with_tracking(step_dict: dict[str, Any]):
                """Execute a single step and track events."""
                step_id = step_dict.get("step_id", "unknown")
                step_name = step_dict.get("name", "Unnamed Step")
                self._current_step = step_id

                # Emit step started event
                self._emit_event(
                    StepEvent(
                        type=StepEventType.STEP_STARTED,
                        step=NormalizedStep.model_validate(step_dict),
                        message=f"Starting step: {step_name}",
                    )
                )

                try:
                    step_result = await workflow.execute_activity(
                        resolve_and_execute_step,
                        args=[step_dict, tenant_id, execution_id, []],
                        activity_id=_sanitize_activity_id(step_dict),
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
                            non_retryable_error_types=["NonRetryableStepError"],
                        ),
                    )

                    step_status = step_result.get("status", "failed")

                    if step_status == "success":
                        self._steps_completed += 1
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
                    # Activity failed after all retries.
                    # Unwrap Temporal's ActivityError wrapper to surface the clean
                    # application-level error message to the frontend instead of
                    # the verbose "Activity error: NonRetryableStepError: ..." string.
                    clean_error = str(e)
                    cause = getattr(e, "cause", None)
                    if cause is not None:
                        # Peel one more layer if the cause itself wraps another error
                        inner = getattr(cause, "cause", None)
                        clean_error = str(inner) if inner is not None else str(cause)

                    self._steps_failed += 1
                    error_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.FAILED,
                        output=None,
                        error=clean_error,
                        duration_ms=0,
                        agent_used=step_dict.get("matched_agent_id"),
                        metadata={"error_type": type(e).__name__},
                    )

                    self._emit_event(
                        StepEvent(
                            type=StepEventType.STEP_FAILED,
                            step=NormalizedStep.model_validate(step_dict),
                            result=error_result,
                            message=f"Step failed: {clean_error}",
                        )
                    )

                    workflow.logger.error(f"Step {step_id} failed after all retries: {clean_error}")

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
                     ↳ Re-check pause gate INSIDE the lock (catches steps that
                       raced past the outer gate before the signal arrived).
                  6. Acquire concurrency semaphore slot (parallelizable path).
                     ↳ Re-check pause gate BEFORE the semaphore (so paused steps
                       do not consume concurrency slots).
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

                # ── 3.5 Mid-run step-selection filter ────────────────────────
                # A step_selection_signal sent to a running workflow updates
                # self._hitl.selected_step_ids mid-flight.  Any step not yet
                # past this point (still waiting for deps or the semaphore) is
                # checked here and skipped if it is no longer in scope.
                # Steps that are already executing (past semaphore acquire) are
                # not affected — they complete normally.
                if not self._hitl.is_step_selected(step_dict):
                    self._steps_skipped += 1
                    self._emit_event(
                        StepEvent(
                            type=StepEventType.STEP_SKIPPED,
                            step=NormalizedStep.model_validate(step_dict),
                            message=f"Skipped — not in step selection: {step_name}",
                        )
                    )
                    workflow.logger.info(
                        f"Skipped step (mid-run selection filter): {step_id} ({step_name})"
                    )
                    skip_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.SKIPPED,
                        duration_ms=0,
                        metadata={"skipped_reason": "not_in_selection"},
                    ).model_dump(mode="json")
                    _mark_done("skipped")
                    return skip_result

                # ── 3.7 Pause gate ─────────────────────────────────────────────
                # If paused, hold steps that have not started yet. In-flight
                # activities continue and complete naturally.
                # workflow.patched() guards existing running workflows: old history
                # has no wait_condition before ActivityTaskScheduled, so replaying
                # with the new code without this guard would cause nondeterminism.
                if workflow.patched("pause_gate_v1"):
                    await workflow.wait_condition(lambda: not self._paused or self._abort_flag)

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
                #
                # Gate 3.5 is re-checked INSIDE each lock below.  This handles
                # sequential plans where all steps have no depends_on and rush
                # past the first gate 3.5 (above) before the signal arrives.
                # Steps queued behind the serial lock / semaphore will see the
                # updated selected_step_ids after the signal has been processed.
                result: dict[str, Any]
                if not is_parallelizable:
                    async with self._serial_lock:
                        workflow.logger.info(
                            f"Serial lock acquired for non-parallelizable step: {step_id}"
                        )
                        # ── Pause re-check INSIDE serial lock (critical) ─────────────
                        # Steps that raced past the outer pause gate (3.7) before the
                        # signal was processed block here WITH the lock held. This
                        # prevents any subsequent step from acquiring the lock and
                        # starting — giving true pause-on-step-boundary semantics.
                        if workflow.patched("pause_gate_v1"):
                            if self._paused:
                                workflow.logger.info(
                                    f"Step {step_id} waiting for resume signal (paused inside serial lock)"
                                )
                            await workflow.wait_condition(lambda: not self._paused or self._abort_flag)
                        if self._abort_flag:
                            self._steps_skipped += 1
                            self._emit_event(
                                StepEvent(
                                    type=StepEventType.STEP_SKIPPED,
                                    step=NormalizedStep.model_validate(step_dict),
                                    message=f"Skipped (aborted while paused): {step_name}",
                                )
                            )
                            workflow.logger.info(
                                f"Skipped step (abort flag set while paused): {step_id} ({step_name})"
                            )
                            _skip = StepResult(
                                step_id=step_id,
                                status=ExecutionStatus.SKIPPED,
                                duration_ms=0,
                                metadata={"skipped_reason": "aborted_while_paused"},
                            ).model_dump(mode="json")
                            _mark_done("skipped")
                            return _skip
                        # ── Gate 3.5 (re-check after lock, catches mid-run signal) ──
                        if not self._hitl.is_step_selected(step_dict):
                            self._steps_skipped += 1
                            self._emit_event(
                                StepEvent(
                                    type=StepEventType.STEP_SKIPPED,
                                    step=NormalizedStep.model_validate(step_dict),
                                    message=f"Skipped — not in step selection: {step_name}",
                                )
                            )
                            workflow.logger.info(
                                f"Skipped step (mid-run selection filter, inside lock): {step_id} ({step_name})"
                            )
                            _skip = StepResult(
                                step_id=step_id,
                                status=ExecutionStatus.SKIPPED,
                                duration_ms=0,
                                metadata={"skipped_reason": "not_in_selection"},
                            ).model_dump(mode="json")
                            _mark_done("skipped")
                            return _skip
                        # ─────────────────────────────────────────────────────────
                        async with semaphore:
                            result = await execute_step_with_tracking(step_dict)
                else:
                    # ── Pause re-check BEFORE semaphore slot (parallelizable) ────────
                    # Avoids holding a semaphore slot while paused. Steps that raced
                    # past the outer pause gate (3.7) queue here without consuming
                    # concurrency slots, so a resume won't flood the semaphore.
                    if workflow.patched("pause_gate_v1"):
                        if self._paused:
                            workflow.logger.info(
                                f"Step {step_id} waiting for resume signal (paused, pre-semaphore)"
                            )
                        await workflow.wait_condition(lambda: not self._paused or self._abort_flag)
                    if self._abort_flag:
                        self._steps_skipped += 1
                        self._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_SKIPPED,
                                step=NormalizedStep.model_validate(step_dict),
                                message=f"Skipped (aborted while paused): {step_name}",
                            )
                        )
                        workflow.logger.info(
                            f"Skipped step (abort flag set while paused): {step_id} ({step_name})"
                        )
                        _skip = StepResult(
                            step_id=step_id,
                            status=ExecutionStatus.SKIPPED,
                            duration_ms=0,
                            metadata={"skipped_reason": "aborted_while_paused"},
                        ).model_dump(mode="json")
                        _mark_done("skipped")
                        return _skip
                    async with semaphore:
                        workflow.logger.info(f"Acquiring slot to execute: {step_id} ({step_name})")
                        # ── Gate 3.5 (re-check after semaphore, catches mid-run signal) ──
                        if not self._hitl.is_step_selected(step_dict):
                            self._steps_skipped += 1
                            self._emit_event(
                                StepEvent(
                                    type=StepEventType.STEP_SKIPPED,
                                    step=NormalizedStep.model_validate(step_dict),
                                    message=f"Skipped — not in step selection: {step_name}",
                                )
                            )
                            workflow.logger.info(
                                f"Skipped step (mid-run selection filter, inside semaphore): {step_id} ({step_name})"
                            )
                            _skip = StepResult(
                                step_id=step_id,
                                status=ExecutionStatus.SKIPPED,
                                duration_ms=0,
                                metadata={"skipped_reason": "not_in_selection"},
                            ).model_dump(mode="json")
                            _mark_done("skipped")
                            return _skip
                        # ──────────────────────────────────────────────────────────────
                        result = await execute_step_with_tracking(step_dict)
                        workflow.logger.info(f"Released slot for: {step_id}")

                # ── 7. Record outcome and release done-event ──────────────────
                result_status = result.get("status") if isinstance(result, dict) else "unknown"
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

            # Launch all steps concurrently (DAG-ordered, semaphore-throttled)
            for step_dict in steps:
                task = asyncio.create_task(throttled_execute(step_dict))
                tasks.append(task)

            results = list(await asyncio.gather(*tasks, return_exceptions=False))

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
                "total_steps": self._total_steps,
                "error": error_msg,
                # Include the full step-lifecycle event log so Temporal's stored
                # return value is the single source of truth for history replay.
                # handle.result() on a completed workflow returns this dict intact.
                "events": list(self._events),
                "metadata": {
                    "executor_backend": "temporal",
                    "execution_mode": "dag_ordered",
                    "max_concurrent_activities": max_concurrent,
                    "strategy": strategy,
                    "model": model,
                    "tenant_id": tenant_id,
                    "execution_id": execution_id,
                    # Stored so reconnect logic can compare against an incoming
                    # step_selection and decide replay vs. fresh execution.
                    "initial_step_selection": initial_step_selection,
                    # Cumulative set of step_ids completed across ALL partial runs
                    # of this canvas workflow (this run + all previous runs).
                    # Used by the continuation-run logic to compute remaining steps.
                    "cumulative_completed_ids": list(
                        set(prior_completed_ids or [])
                        | {
                            (ev.get("step_id") or (ev.get("step") or {}).get("step_id"))
                            for ev in self._events
                            if ev.get("type") == "step_completed"
                        }
                        - {None}
                    ),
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
                        # Cumulative count across ALL partial runs (prior + this run).
                        # Used by journey_builder_service COMPLETE gate so it fires
                        # correctly even across server restarts or multi-run sessions.
                        "cumulative_completed_count": len(
                            set(prior_completed_ids or [])
                            | {
                                (ev.get("step_id") or (ev.get("step") or {}).get("step_id"))
                                for ev in self._events
                                if ev.get("type") == "step_completed"
                            }
                            - {None}
                        ),
                    },
                )
            )

            workflow.logger.info(
                f"Journey execution {execution_id} finished: {overall_status}, "
                f"completed={self._steps_completed}, failed={self._steps_failed}, "
                f"duration={total_duration_ms}ms"
            )

            # Always return execution_result — whether success or failed steps.
            # A journey where some steps failed is a valid business outcome, not
            # an infrastructure crash.  Returning (not raising) means:
            #   1. Temporal marks the workflow as COMPLETED (not FAILED).
            #   2. handle.result() can retrieve the full execution_result + events
            #      even after the workflow closes, enabling history replay.
            # Infrastructure crashes (unexpected exceptions) still propagate via
            # the outer except block and Temporal marks those as FAILED.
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
    async def pause_signal(self) -> None:
        """Signal: pause workflow execution for steps not yet started."""
        if not self._paused:
            self._paused = True
            self._status = "paused"
            self._emit_event(
                StepEvent(
                    type=StepEventType.EXECUTION_PAUSED,
                    message="Execution paused — waiting for resume signal.",
                )
            )

    @workflow.signal
    async def resume_signal(self) -> None:
        """Signal: resume a paused workflow execution."""
        if self._paused:
            self._paused = False
            self._status = "running"
            self._emit_event(
                StepEvent(
                    type=StepEventType.EXECUTION_RESUMED,
                    message="Execution resumed.",
                )
            )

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
            "paused": self._paused,
            # HITL state (used by intent detectors in execution_orchestrator)
            "awaiting_selection": self._hitl.awaiting_selection,
            "awaiting_approval_for": self._hitl.awaiting_approval_for,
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
            "paused": self._paused,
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
