"""
Tool Execution Handler for Temporal Workflow

Encapsulates the step/tool execution logic extracted from JourneyExecutionWorkflow:
- execute_step_with_tracking: Runs a single step activity with HITL loop
- throttled_execute: DAG-aware wrapper with dependency waiting, concurrency
  throttling, and pre/post approval gates
"""

import asyncio
import json as _json
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError

with workflow.unsafe.imports_passed_through():
    from execution_service.executor.models import (
        ExecutionStatus,
        NormalizedStep,
        StepEvent,
        StepEventType,
        StepResult,
    )
    from execution_service.executor.temporal.activities import resolve_and_execute_step
from utils.control_team_event_emitter import emit_control_team_event


def _sanitize_activity_id(step_dict: dict[str, Any]) -> str:
    """
    Build a human-readable activity_id from the step payload.

    Temporal requires activity_id to be unique within a workflow execution
    and to contain only alphanumerics, hyphens, and underscores.

    Examples:
        "Step: 1" + "Legacy Assessment" → "step-1_Legacy-Assessment"
    """
    import re

    raw_name = step_dict.get("name", "step")
    raw_id = step_dict.get("step_id", step_dict.get("step_number", "unknown"))

    # Normalise step_id: "Step: 3" → "step-3"
    num_match = re.search(r"(\d+)", str(raw_id))
    step_tag = f"step-{num_match.group(1)}" if num_match else str(raw_id)

    # Sanitise step name: keep alphanumerics, hyphens, underscores, spaces → hyphens
    safe_name = re.sub(r"[^a-zA-Z0-9_\- ]", "", raw_name).strip()
    safe_name = re.sub(r"\s+", "-", safe_name)[:60]  # cap length

    return f"{step_tag}_{safe_name}"


def _should_emit_tool_hitl_event(scenario: str, tool_name: str) -> bool:
    return not (
        scenario == "async_agent_polling"
        and tool_name == "medical-medicine-async-001"
    )


class ToolExecutionHandler:
    """
    Handles step/tool execution within a Temporal workflow.

    Receives a reference to the workflow instance to access shared state
    (events, HITL handler, step tracking counters, DAG state, locks).
    """

    def __init__(
        self,
        wf: Any,
        tenant_id: str,
        execution_id: str,
        semaphore: asyncio.Semaphore,
        presigned_urls: list[str] | None = None,
    ) -> None:
        self._wf = wf
        self._tenant_id = tenant_id
        self._execution_id = execution_id
        self._semaphore = semaphore
        self._presigned_urls = presigned_urls

    async def execute_step_with_tracking(
        self, step_dict: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute a single step and track events."""
        wf = self._wf
        tenant_id = self._tenant_id
        execution_id = self._execution_id

        step_id = step_dict.get("step_id", "unknown")
        step_name = step_dict.get("name", "Unnamed Step")
        wf._current_step = step_id

        # Build previous_results from all completed steps so the
        # LLM payload analyzer can extract values from earlier steps.
        # Uses depends_on for ordering preference but includes ALL
        # completed results so transitive context is available.
        depends_on: list[str] = step_dict.get("depends_on") or []
        previous_results_for_step: list[dict[str, Any]] = []
        # First add direct dependencies (in declared order)
        for dep_id in depends_on:
            if dep_id in wf._step_result_dicts:
                previous_results_for_step.append(wf._step_result_dicts[dep_id])
        # Then add remaining completed steps (preserves broader context)
        for sid, sdict in wf._step_result_dicts.items():
            if sid not in depends_on:
                previous_results_for_step.append(sdict)

        workflow.logger.info(
            f"[EXEC] Step {step_id} ({step_name}): "
            f"previous_results={len(previous_results_for_step)} steps available "
            f"(from _step_result_dicts={list(wf._step_result_dicts.keys())}), "
            f"depends_on={depends_on}"
        )

        # Emit step started event
        wf._emit_event(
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
                    args=[
                        _current_step_dict,
                        tenant_id,
                        execution_id,
                        previous_results_for_step,
                        self._presigned_urls,
                    ],
                    activity_id=_sanitize_activity_id(_current_step_dict),
                    # Covers 3 attempts × (agent call ≤ ~5 min) + backoff headroom.
                    start_to_close_timeout=timedelta(minutes=20),
                    heartbeat_timeout=timedelta(
                        minutes=15
                    ),  # > 620s agent HTTP timeout
                    retry_policy=RetryPolicy(
                        # 5s → 10s → 20s backoff — gives agent backend time to recover.
                        initial_interval=timedelta(seconds=5),
                        backoff_coefficient=2.0,
                        maximum_interval=timedelta(seconds=60),
                        maximum_attempts=3,  # 1 original + 2 retries
                        # Stop immediately for deterministic 4xx errors;
                        # only RetryableStepError (transient 5xx / network)
                        # will consume retry attempts.
                        non_retryable_error_types=[
                            "NonRetryableStepError",
                            "HITLRequired",
                        ],
                    ),
                )
                # Activity completed successfully (or with a normal failure)
                break

            except (ActivityError, ApplicationError) as _act_err:
                # Unwrap ActivityError → ApplicationError (Temporal wraps activity
                # failures in ActivityError whose `cause` is the ApplicationError)
                app_err = _act_err
                if isinstance(_act_err, ActivityError) and isinstance(
                    _act_err.cause, ApplicationError
                ):
                    app_err = _act_err.cause

                is_hitl_required = (
                    isinstance(app_err, ApplicationError)
                    and app_err.type == "HITLRequired"
                )

                if is_hitl_required:
                    # ── HITL signal raised by _hitl_pause() in the activity ──
                    hitl_msg = str(app_err.message) or ""
                    hitl_ctx: dict = {}
                    if hitl_msg.startswith("HITL_REQUIRED:"):
                        try:
                            hitl_ctx = _json.loads(hitl_msg[len("HITL_REQUIRED:") :])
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
                    agent_id = step_dict.get("matched_agent_id") or ""
                    execution_mode = step_dict.get("execution_mode", "agent")
                    mcp_tool = step_dict.get("mcp_tool_name") or ""
                    tool_chain = step_dict.get("tool_chain") or []

                    # Distinguish agent failures from MCP tool failures
                    if execution_mode == "mcp" and (mcp_tool or tool_chain):
                        # Tool execution failure
                        failed_tool = mcp_tool or (tool_chain[-1] if tool_chain else "")
                        hitl_ctx = {
                            "scenario": "tool_failure",
                            "message": (
                                f"Step '{step_name}' — tool '{failed_tool}' failed. "
                                "Choose how to proceed: retry, skip, or abort."
                            ),
                            "tool_name": failed_tool,
                            "agent_name": "",
                            "step_name": step_name,
                            "error": error_str,
                            "options": ["retry", "skip", "abort"],
                        }
                    else:
                        # Agent execution failure
                        hitl_ctx = {
                            "scenario": "tool_failure",
                            "message": (
                                f"Step '{step_name}' — agent '{agent_id}' failed. "
                                "Choose how to proceed: retry, skip, or abort."
                            ),
                            "tool_name": "",
                            "agent_name": agent_id,
                            "step_name": step_name,
                            "error": error_str,
                            "options": ["retry", "skip", "abort"],
                        }

                        # Emit step_lifecycle eventStatus=failed before HITL
                        # so the frontend knows the agent errored out.
                        wf._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_FAILED,
                                step=NormalizedStep.model_validate(_current_step_dict),
                                message=f"Step {step_id}: failed",
                                result=StepResult(
                                    step_id=step_id,
                                    status=ExecutionStatus.FAILED,
                                    output=None,
                                    error=error_str,
                                    duration_ms=0,
                                    agent_used=agent_id,
                                    metadata={
                                        "agent_name": agent_id,
                                        "error_type": "AgentExecutionError",
                                    },
                                ),
                            )
                        )

                tool_name = (
                    hitl_ctx.get("tool_name") or hitl_ctx.get("agent_name") or step_name
                )
                scenario = hitl_ctx.get("scenario", "tool_failure")
                timeout_hours = hitl_ctx.get("timeout_hours", 1.0)

                # Emit the HITL SSE event so the frontend renders the pause UI
                event_type_map = {
                    "list_selection": StepEventType.TOOL_AWAITING_LIST_SELECTION,
                    "missing_input": StepEventType.TOOL_AWAITING_MISSING_INPUT,
                    "file_upload": StepEventType.TOOL_AWAITING_FILE_UPLOAD,
                    "conversational": StepEventType.TOOL_AWAITING_CONVERSATIONAL,
                    "approval": StepEventType.TOOL_AWAITING_APPROVAL,
                    "tool_failure": StepEventType.TOOL_AWAITING_FAILURE_ACTION,
                    "async_agent_polling": StepEventType.TOOL_AWAITING_ASYNC_AGENT,
                }
                sse_event_type = event_type_map.get(
                    scenario, StepEventType.TOOL_AWAITING_FAILURE_ACTION
                )
                if _should_emit_tool_hitl_event(scenario, tool_name):
                    wf._emit_event(
                        StepEvent(
                            type=sse_event_type,
                            step=NormalizedStep.model_validate(_current_step_dict),
                            message=hitl_ctx.get("message", "Human input required."),
                            hitl_context=hitl_ctx,
                        )
                    )

                # Wait for the hitl_tool_response_signal
                response = await wf._hitl.wait_for_tool_hitl(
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
                            wf._step_tool_result_checkpoints.get(step_id, [])
                        )
                        continue
                    if scenario == "tool_failure":
                        # Timeout on failure decision → abort the step
                        wf._steps_failed += 1
                        wf._abort_flag = True
                        timeout_fail = StepResult(
                            step_id=step_id,
                            status=ExecutionStatus.FAILED,
                            output=None,
                            error=f"HITL timeout: step '{step_name}' aborted (no response)",
                            duration_ms=0,
                        ).model_dump(mode="json")
                        wf._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_FAILED,
                                step=NormalizedStep.model_validate(_current_step_dict),
                                message=f"Step aborted (HITL timeout): {step_name}",
                            )
                        )
                        return timeout_fail
                    # approval / file_upload timeout → skip the step
                    wf._steps_skipped += 1
                    skip_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.SKIPPED,
                        duration_ms=0,
                        metadata={"skipped_reason": f"hitl_timeout_{scenario}"},
                    ).model_dump(mode="json")
                    wf._emit_event(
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
                    wf._steps_failed += 1
                    wf._abort_flag = True
                    abort_result = StepResult(
                        step_id=step_id,
                        status=ExecutionStatus.FAILED,
                        output=None,
                        error=f"Step '{step_name}' aborted by user via HITL",
                        duration_ms=0,
                    ).model_dump(mode="json")
                    wf._emit_event(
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
                        wf._step_tool_result_checkpoints.get(step_id, [])
                    )
                    _current_step_dict["_hitl_response"] = (
                        response
                        if isinstance(response, dict)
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
                    emit_control_team_event(
                        {
                            "type": "event",
                            "eventName": "step_lifecycle",
                            "eventStatus": "retry",
                            "eventMessage": f"Step retry triggered: {step_name}",
                            "data": {
                                "step_id": step_id,
                                "step_number": step_dict.get("step_number"),
                                "step_name": step_name,
                                "tool_name": tool_name,
                                "scenario": scenario,
                                "decision": decision,
                                "error": hitl_ctx.get("error"),
                            },
                        }
                    )
                    _current_step_dict = {
                        k: v
                        for k, v in _current_step_dict.items()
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
                        wf._step_tool_result_checkpoints.get(step_id, [])
                    )
                    _current_step_dict["_hitl_response"] = (
                        response
                        if isinstance(response, dict)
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

                # ── Async agent polling: user reviewed agent response ──────────
                if scenario == "async_agent_polling":
                    if decision == "reject":
                        # User rejected the agent response — abort the step
                        wf._steps_failed += 1
                        wf._abort_flag = True
                        reject_result = StepResult(
                            step_id=step_id,
                            status=ExecutionStatus.FAILED,
                            output=None,
                            error=f"Step '{step_name}' — agent response rejected by user",
                            duration_ms=0,
                        ).model_dump(mode="json")
                        wf._emit_event(
                            StepEvent(
                                type=StepEventType.STEP_FAILED,
                                step=NormalizedStep.model_validate(_current_step_dict),
                                message=f"Agent response rejected: {step_name}",
                            )
                        )
                        return reject_result

                    # "accept" or any other decision — use the agent response
                    # as the step output. The user may also provide modified
                    # output via the "output" field in their response.
                    user_output = (
                        response.get("output")
                        if isinstance(response, dict)
                        else None
                    )
                    # Fall back to the original agent_response from hitl_ctx
                    final_output = user_output or hitl_ctx.get("agent_response", "")
                    _current_step_dict = dict(_current_step_dict)
                    _current_step_dict["_hitl_response"] = {
                        "scenario": "async_agent_polling",
                        "output": final_output,
                        "output_data": (
                            response.get("output_data", {})
                            if isinstance(response, dict)
                            else {}
                        ),
                        "decision": decision or "accept",
                    }
                    workflow.logger.info(
                        f"[HITL-TOOL] User accepted async agent response for step {step_id}. "
                        f"Injecting output (len={len(str(final_output))}) and re-running."
                    )
                    continue

                # ── Pre-execution HITL (approval, missing_input, etc.) ─────────
                # or tool_failure with unrecognised/missing decision → inject + retry
                _current_step_dict = dict(_current_step_dict)
                _current_step_dict["_completed_tool_results"] = list(
                    wf._step_tool_result_checkpoints.get(step_id, [])
                )
                _current_step_dict["_hitl_response"] = (
                    response
                    if isinstance(response, dict)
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
                wf._steps_completed += 1
                wf._step_tool_result_checkpoints.pop(step_dict.get("step_id", ""), None)

                # Per-tool TOOL_RESULT events are now emitted in real-time
                # via the tool_result_signal handler (activity signals the
                # workflow after each tool).  No batch emission needed here.

                wf._emit_event(
                    StepEvent(
                        type=StepEventType.STEP_COMPLETED,
                        step=NormalizedStep.model_validate(step_dict),
                        result=StepResult.model_validate(step_result),
                        message=f"Completed step: {step_name}",
                    )
                )
            else:
                wf._steps_failed += 1
                wf._abort_flag = True
                wf._step_tool_result_checkpoints.pop(step_dict.get("step_id", ""), None)
                wf._emit_event(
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
            wf._steps_failed += 1
            wf._abort_flag = True
            error_result = StepResult(
                step_id=step_id,
                status=ExecutionStatus.FAILED,
                output=None,
                error=str(e),
                duration_ms=0,
                agent_used=step_dict.get("matched_agent_id"),
                metadata={"error_type": type(e).__name__},
            )

            wf._emit_event(
                StepEvent(
                    type=StepEventType.STEP_FAILED,
                    step=NormalizedStep.model_validate(step_dict),
                    result=error_result,
                    message=f"Step failed after retries: {e}",
                )
            )

            workflow.logger.error(f"Step {step_id} failed after all retries: {e}")

            return error_result.model_dump(mode="json")

    async def throttled_execute(self, step_dict: dict[str, Any]) -> dict[str, Any]:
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
        wf = self._wf
        semaphore = self._semaphore

        step_id = step_dict.get("step_id", "unknown")
        step_name = step_dict.get("name", "Unnamed Step")
        is_parallelizable = step_dict.get("is_parallelizable", True)
        depends_on: list[str] = step_dict.get("depends_on") or []

        def _mark_done(status: str) -> None:
            """Record final status and release the done-event."""
            wf._step_results[step_id] = status
            ev = wf._step_done_events.get(step_id)
            if ev:
                ev.set()

        # ── 1. Wait for declared dependencies ────────────────────────
        for dep_id in depends_on:
            dep_event = wf._step_done_events.get(dep_id)
            if dep_event:
                await dep_event.wait()
            # If dep is not in the execution set we just continue
            # (it was filtered out by initial selection or doesn't exist).

        # ── 2. Cascade-skip if any dep failed or was skipped ──────────
        failed_deps = [
            d for d in depends_on if wf._step_results.get(d) in ("failed", "skipped")
        ]
        if failed_deps:
            wf._steps_skipped += 1
            skip_result = StepResult(
                step_id=step_id,
                status=ExecutionStatus.SKIPPED,
                duration_ms=0,
                metadata={
                    "skipped_reason": "dependency_failed",
                    "failed_deps": failed_deps,
                },
            ).model_dump(mode="json")
            wf._emit_event(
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
        if wf._abort_flag:
            wf._steps_skipped += 1
            wf._emit_event(
                StepEvent(
                    type=StepEventType.STEP_SKIPPED,
                    step=NormalizedStep.model_validate(step_dict),
                    message=f"Skipped (earlier step failed): {step_name}",
                )
            )
            workflow.logger.info(
                f"Skipped step (abort flag set): {step_id} ({step_name})"
            )
            skip_result = StepResult(
                step_id=step_id,
                status=ExecutionStatus.SKIPPED,
                duration_ms=0,
                metadata={"skipped_reason": "earlier_step_failed"},
            ).model_dump(mode="json")
            _mark_done("skipped")
            return skip_result

        # ── 3b. Manual pause gate ─────────────────────────────────────
        if wf._manual_pause_flag:
            wf._emit_event(
                StepEvent(
                    type=StepEventType.EXECUTION_PAUSED,
                    message=f"Journey paused manually before step: {step_name}",
                    hitl_context={
                        "pause_type": "manual",
                        "next_step_id": step_id,
                        "next_step_name": step_name,
                    },
                )
            )
            workflow.logger.info(
                f"Manual pause active — holding before step {step_id} ({step_name})"
            )
            await workflow.wait_condition(lambda: not wf._manual_pause_flag)
            wf._emit_event(
                StepEvent(
                    type=StepEventType.EXECUTION_RESUMED,
                    message="Journey resumed",
                )
            )
            workflow.logger.info(f"Manual pause lifted — resuming step {step_id}")

        # ── 4. HITL pre-execution approval gate ───────────────────────
        hitl = wf._hitl.get_hitl_config(step_dict)
        if hitl and hitl.approval_mode == "pre":
            decision = await wf._hitl.wait_for_step_approval(step_dict, "pre")
            if decision.decision != "approved":
                wf._steps_skipped += 1
                wf._emit_event(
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
            async with wf._serial_lock:
                workflow.logger.info(
                    f"Serial lock acquired for non-parallelizable step: {step_id}"
                )
                async with semaphore:
                    result = await self.execute_step_with_tracking(step_dict)
        else:
            async with semaphore:
                workflow.logger.info(
                    f"Acquiring slot to execute: {step_id} ({step_name})"
                )
                result = await self.execute_step_with_tracking(step_dict)
                workflow.logger.info(f"Released slot for: {step_id}")

        # ── 7. Record outcome and release done-event ──────────────────
        result_status = result.get("status") if isinstance(result, dict) else "unknown"
        # Store full result dict so downstream steps can use it as
        # previous_results context for LLM payload generation.
        if isinstance(result, dict) and result_status == "success":
            wf._step_result_dicts[step_id] = result
        _mark_done(
            result_status if result_status in ("success", "failed") else "failed"
        )

        # ── 8. HITL post-execution review gate ────────────────────────
        if hitl and hitl.approval_mode == "post":
            if result_status == "success":
                decision = await wf._hitl.wait_for_step_approval(step_dict, "post")
                if decision.decision == "rejected":
                    # Soft failure: mark rejected but do NOT set _abort_flag
                    wf._steps_failed += 1
                    wf._steps_completed = max(0, wf._steps_completed - 1)
                    wf._emit_event(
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
                    wf._step_results[step_id] = "failed"

        return result
