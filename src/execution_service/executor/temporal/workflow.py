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
    from execution_service.executor.models import (
        ExecutionStatus,
        NormalizedStep,
        StepEvent,
        StepEventType,
        StepResult,
    )
    from execution_service.executor.temporal.dag_utils import (
        build_execution_dag,
        detect_dag_cycle,
        ensure_sequential_deps,
        expand_selection_with_deps,
    )
    from execution_service.executor.temporal.hitl_handler import HITLHandler
    from execution_service.executor.temporal.tool_execution_handler import (
        ToolExecutionHandler,
    )
    from execution_service.executor.temporal.activities import (
        finalize_journey_execution,
    )

    # Expose tool-level HITL event type names for convenient access in workflow code
    _TOOL_HITL_AWAITING_TYPES = {
        StepEventType.TOOL_AWAITING_LIST_SELECTION,
        StepEventType.TOOL_AWAITING_MISSING_INPUT,
        StepEventType.TOOL_AWAITING_FILE_UPLOAD,
        StepEventType.TOOL_AWAITING_CONVERSATIONAL,
        StepEventType.TOOL_AWAITING_APPROVAL,
        StepEventType.TOOL_AWAITING_FAILURE_ACTION,
    }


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
        # Full plan step count — never reduced by partial step selection.
        self._plan_total_steps: int = 0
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
        # ── Manual pause/resume ─────────────────────────────────────────────
        self._manual_pause_flag: bool = False

    @staticmethod
    def _journey_id_from_exec_workflow_id(exec_workflow_id: str) -> str | None:
        if exec_workflow_id.startswith("exec-"):
            parts = exec_workflow_id.split("-", 2)
            if len(parts) == 3:
                return parts[2]
        return None

    async def _finalize_journey_store(self, tenant_id: str, overall_status: str) -> None:
        """Durable sync of results to JourneyStoreWorkflow (via activity)."""
        journey_id = self._journey_id_from_exec_workflow_id(
            workflow.info().workflow_id
        )
        if not journey_id:
            workflow.logger.warning(
                "Cannot finalize journey store — unparseable exec workflow id"
            )
            return

        payload = {
            "tenant_id": tenant_id,
            "journey_id": journey_id,
            "exec_status": overall_status,
            "step_results": dict(self._step_result_dicts),
            "current_step": self._current_step,
            "plan_total_steps": self._plan_total_steps,
        }
        try:
            await workflow.execute_activity(
                finalize_journey_execution,
                args=[payload],
                start_to_close_timeout=timedelta(minutes=2),
                retry_policy=RetryPolicy(maximum_attempts=5),
            )
        except Exception as e:
            workflow.logger.warning(
                f"Journey store finalize activity failed for {journey_id}: {e}"
            )

    @workflow.run
    async def run(
        self,
        plan_dict: dict[str, Any],
        tenant_id: str,
        execution_id: str,
        initial_step_selection: dict[str, Any] | None = None,
        presigned_urls: list[str] | None = None,
        prior_step_results: dict[str, dict[str, Any]] | None = None,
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
            presigned_urls: Optional list of presigned URLs for multi-file input
            prior_step_results: Step results from previous executions (loaded from
                the store workflow). Pre-populates _step_result_dicts so that
                manual step-by-step execution can access prior outputs as
                previous_results context.

        Returns:
            Serialized ExecutionResult as dict
        """
        # Pre-load results from previous executions so subsequent manual
        # step runs can access prior step outputs as previous_results.
        if prior_step_results:
            self._step_result_dicts.update(prior_step_results)
            workflow.logger.info(
                f"Pre-loaded {len(prior_step_results)} prior step results "
                f"from store workflow"
            )

        # Ensure prior_step_results is always a dict for downstream checks
        if not prior_step_results:
            prior_step_results = {}

        steps = plan_dict.get("steps", [])
        strategy = plan_dict.get("strategy")
        model = plan_dict.get("model")
        self._plan_total_steps = len(steps)
        self._total_steps = self._plan_total_steps
        self._status = "running"
        # Store for signal handler resolution (mid-run signals still supported)
        self._hitl.all_steps = steps

        # ── Carry journey-level metadata onto every step_dict ────────────────
        # The normalizer puts journey-wide values (e.g. ITSM repo_url /
        # branch / github_token from PROJECT_CONTEXT) onto
        # ``NormalizedPlan.metadata`` which serialises into
        # ``plan_dict["metadata"]``.  We attach a sanitised copy onto each
        # step_dict under the reserved private key ``_plan_metadata`` so
        # the Temporal activity can merge it into ``StepContext.metadata``
        # without changing the activity's positional argument signature
        # (which would break in-flight workflow histories).  Internal
        # bookkeeping keys are filtered out — only journey-level values
        # surface to the step context.
        _plan_metadata_raw = plan_dict.get("metadata") or {}
        _INTERNAL_METADATA_KEYS = {
            "original_matches",
            "original_unassigned",
        }
        _plan_metadata = {
            k: v
            for k, v in _plan_metadata_raw.items()
            if k not in _INTERNAL_METADATA_KEYS
        }
        if _plan_metadata:
            for _s in steps:
                # Use a private-prefixed key so it never collides with a
                # legitimate NormalizedStep field; the activity pops it
                # before validating the step dict against the model.
                _s["_plan_metadata"] = _plan_metadata
            workflow.logger.info(
                f"Attached plan-level metadata to {len(steps)} step(s): "
                f"keys={list(_plan_metadata.keys())}"
            )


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
                # ── Validate prerequisites exist in prior results ─────────
                # If an auto-added dependency was never executed (not in
                # prior_step_results with status "success"), the user is
                # trying to skip ahead. Block execution entirely.
                missing_prereqs = [
                    dep_id
                    for dep_id in auto_added
                    if dep_id not in prior_step_results
                    or prior_step_results.get(dep_id, {}).get("status") != "success"
                ]
                if missing_prereqs:
                    # Determine which step(s) the user actually requested
                    requested = sorted(
                        self._hitl.selected_step_ids - set(auto_added)
                    )
                    err_msg = (
                        f"Cannot execute {requested} — prerequisite step(s) "
                        f"{missing_prereqs} have not been executed. "
                        "Execution must be sequential."
                    )
                    self._status = "failed"
                    self._emit_event(
                        StepEvent(
                            type=StepEventType.EXECUTION_FAILED,
                            message=err_msg,
                            execution_summary={
                                "steps_completed": 0,
                                "steps_failed": 0,
                                "steps_skipped": 0,
                                "total_steps": 0,
                            },
                        )
                    )
                    raise ApplicationError(
                        err_msg,
                        non_retryable=True,
                        type="MissingPrerequisiteError",
                    )

                # ── Filter out already-completed prerequisite steps ───────
                # Auto-added deps that already succeeded in a prior run are
                # removed from the execution set entirely — no tasks, no
                # events. Their done-events will be pre-set below so
                # downstream steps resolve their dependency waits immediately.
                already_completed_deps = [
                    dep_id
                    for dep_id in auto_added
                    if dep_id in prior_step_results
                    and prior_step_results[dep_id].get("status") == "success"
                ]

                if already_completed_deps:
                    # Remove already-completed deps from the execution steps
                    steps = [
                        s
                        for s in self._hitl.all_steps
                        if self._hitl.is_step_selected(s)
                        and s.get("step_id") not in already_completed_deps
                    ]
                    self._total_steps = len(steps)
                    workflow.logger.info(
                        f"Filtered out already-completed prerequisite steps: "
                        f"{already_completed_deps} — only executing {len(steps)} step(s)"
                    )
                else:
                    # All auto-added deps are missing (should not reach here
                    # since missing_prereqs check above would have fired)
                    self._hitl.selected_step_ids = expanded
                    steps = [
                        s
                        for s in self._hitl.all_steps
                        if self._hitl.is_step_selected(s)
                    ]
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
                    workflow.logger.info(
                        f"Auto-expanded selection with deps: {auto_added}"
                    )

        # ── Pure sequential ordering ─────────────────────────────────────────
        # Clear any LLM-generated depends_on to avoid cycles, then inject
        # simple sequential deps: each step waits for the previous one.
        for s in steps:
            s["depends_on"] = []
        steps = ensure_sequential_deps(steps)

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

        # ── Pre-set done-events for already-completed prerequisite steps ─────
        # These steps were filtered out of the execution set above but
        # downstream steps may still reference them in depends_on.  Mark
        # them as resolved so dependency waits pass through immediately.
        if prior_step_results and initial_step_selection:
            for prior_id, prior_result in prior_step_results.items():
                if prior_result.get("status") == "success" and prior_id not in self._step_done_events:
                    ev = asyncio.Event()
                    ev.set()
                    self._step_done_events[prior_id] = ev
                    self._step_results[prior_id] = "success"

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
            tasks = []
            semaphore = asyncio.Semaphore(max_concurrent)
            tool_handler = ToolExecutionHandler(
                self,
                tenant_id,
                execution_id,
                semaphore,
                presigned_urls=presigned_urls,
            )

            for step_dict in steps:
                task = asyncio.create_task(tool_handler.throttled_execute(step_dict))
                tasks.append(task)

            # Wait for all steps to complete
            results = await asyncio.gather(*tasks, return_exceptions=False)

            # ── Calculate final stats ──────────────────────────────────────
            workflow_end = workflow.now()
            total_duration_ms = int(
                (workflow_end - workflow_start).total_seconds() * 1000
            )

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
                await self._finalize_journey_store(tenant_id, overall_status)
                raise ApplicationError(
                    f"Journey execution failed: {error_msg} — "
                    f"{self._steps_failed} step(s) failed, "
                    f"{self._steps_completed} completed successfully. "
                    f"See workflow event history for per-step details.",
                    non_retryable=True,
                    type="JourneyExecutionFailed",
                )

            await self._finalize_journey_store(tenant_id, overall_status)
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

            await self._finalize_journey_store(tenant_id, "failed")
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
    async def async_agent_callback_signal(self, payload: dict[str, Any]) -> None:
        """Persist an async-agent callback and resume on terminal updates."""
        progress = payload.get("progress")
        status = str(payload.get("status", "processing")).lower()
        step_id = payload.get("step_id", "")
        agent_id = payload.get("agent_id") or payload.get("tool_name", "")

        if payload.get("event_type") == "hitl":
            hitl_data = payload.get("data") or {}
            scenario = hitl_data.get("scenario", "medical_medicine_approval")
            event_type = (
                StepEventType.TOOL_AWAITING_CONVERSATIONAL
                if scenario == "medical_medicine_input"
                else StepEventType.TOOL_AWAITING_APPROVAL
            )
            self._emit_event(
                StepEvent(
                    type=event_type,
                    message=payload.get("message") or "Medical review approval required.",
                    hitl_context={
                        **hitl_data,
                        "scenario": scenario,
                        "tool_name": agent_id,
                        "tool_index": payload.get("tool_index", 0),
                        "step_id": step_id,
                        "progress": progress,
                    },
                )
            )
            return

        self._emit_event(
            StepEvent(
                type=StepEventType.ASYNC_AGENT_CALLBACK,
                message=payload.get("message") or f"Async agent progress: {progress}%",
                hitl_context=payload,
            )
        )

        if status not in {"completed", "success", "failed", "error"}:
            return

        response = {
            **payload,
            "step_id": step_id,
            "tool_name": agent_id,
            "scenario": "async_agent_polling",
            "decision": "reject" if status in {"failed", "error"} else "accept",
            "output": payload.get("output", ""),
            "output_data": payload.get("output_data", {}),
        }
        self._hitl.handle_tool_hitl_signal(response)

    @workflow.signal
    async def update_step_output_signal(self, payload: dict[str, Any]) -> None:
        """Signal: update a completed step's output text.

        Allows users to edit a step's output between manual step executions
        so subsequent steps receive the modified content as previous_results.

        Payload: {"step_id": "...", "output": "..."}
        """
        step_id = payload.get("step_id")
        output = payload.get("output")
        if not step_id or output is None:
            workflow.logger.warning(
                "update_step_output_signal received without step_id/output — ignoring"
            )
            return
        if step_id not in self._step_result_dicts:
            workflow.logger.warning(
                f"update_step_output_signal: step_id={step_id} not found in results"
            )
            return
        self._step_result_dicts[step_id]["output"] = output
        workflow.logger.info(
            f"Step output updated via signal: step_id={step_id}, "
            f"new_length={len(output)}"
        )

    @workflow.signal
    async def manual_pause_signal(self) -> None:
        """Signal: manually pause journey execution between steps."""
        self._manual_pause_flag = True
        workflow.logger.info("Manual pause signal received — execution will pause before next step")

    @workflow.signal
    async def manual_resume_signal(self) -> None:
        """Signal: resume a manually paused journey."""
        self._manual_pause_flag = False
        workflow.logger.info("Manual resume signal received — execution resuming")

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
            checkpoints = [
                entry for entry in checkpoints if entry.get("tool_index") != tool_index
            ]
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
            # Manual pause state
            "manually_paused": self._manual_pause_flag,
        }

    @workflow.query
    def get_step_results(self) -> dict[str, dict[str, Any]]:
        """Query handler: return all step result dicts keyed by step_id."""
        return dict(self._step_result_dicts)

    @workflow.query
    def get_plan_steps(self) -> list[dict[str, Any]]:
        """Query handler: return original NormalizedStep dicts with phase metadata.

        Each step dict carries ``phase``, ``phase_description``, ``sub_phase``,
        ``sub_phase_description``, ``name``, ``step_id`` etc. — everything the
        status renderer needs to display phase-level progress.
        """
        return list(self._hitl.all_steps)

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
