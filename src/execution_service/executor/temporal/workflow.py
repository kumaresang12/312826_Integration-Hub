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
import json
import os
from typing import Any

from temporalio import workflow
from temporalio.exceptions import ApplicationError

# Maximum concurrent activities (configurable via env var)
# Default to 1 (sequential) because agent backend cannot handle concurrency
MAX_CONCURRENT_ACTIVITIES = int(os.getenv("EXECUTOR_MAX_CONCURRENT_ACTIVITIES", "1"))
QUERY_EVENT_BATCH_SIZE = int(os.getenv("EXECUTOR_TEMPORAL_QUERY_EVENT_BATCH_SIZE", "50"))
QUERY_EVENT_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_QUERY_EVENT_MAX_CHARS", "1048576")
)
QUERY_EVENT_STRING_MAX_CHARS = int(
    os.getenv("EXECUTOR_TEMPORAL_QUERY_EVENT_STRING_MAX_CHARS", "1048576")
)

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
        expand_selection_with_deps,
    )
    from execution_service.executor.temporal.hitl_handler import HITLHandler
    from execution_service.executor.temporal.tool_execution_handler import (
        ToolExecutionHandler,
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
        self._pending_tool_result_chunks: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _tool_result_chunk_key(tool_result: dict[str, Any]) -> str | None:
        step_id = tool_result.get("step_id")
        tool_index = tool_result.get("tool_index")
        if not step_id or not isinstance(tool_index, int):
            return None
        return f"{step_id}:{tool_index}"

    def _record_tool_result(self, tool_result: dict[str, Any]) -> None:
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

    def _handle_chunked_tool_result_signal(self, tool_result: dict[str, Any]) -> None:
        chunk_key = self._tool_result_chunk_key(tool_result)
        if chunk_key is None:
            return

        chunk_index = tool_result.get("chunk_index")
        chunk_count = tool_result.get("chunk_count")
        chunk_text = tool_result.get("tool_output_chunk", "")
        if not isinstance(chunk_index, int) or not isinstance(chunk_count, int):
            return
        if chunk_count <= 0 or chunk_index < 0 or chunk_index >= chunk_count:
            return

        pending = self._pending_tool_result_chunks.get(chunk_key)
        if pending is None or pending.get("chunk_count") != chunk_count:
            base_payload = {
                key: value
                for key, value in tool_result.items()
                if key
                not in {
                    "signal_type",
                    "signal_payload_chunked",
                    "chunk_index",
                    "chunk_count",
                    "tool_output_chunk",
                }
            }
            pending = {
                "chunk_count": chunk_count,
                "chunks": [None] * chunk_count,
                "payload": base_payload,
            }
            self._pending_tool_result_chunks[chunk_key] = pending

        pending["chunks"][chunk_index] = chunk_text
        payload = pending["payload"]
        if "raw_result" not in payload and "raw_result" in tool_result:
            payload["raw_result"] = tool_result["raw_result"]
        if tool_result.get("image_url"):
            payload["image_url"] = tool_result["image_url"]

        if any(chunk is None for chunk in pending["chunks"]):
            return

        full_payload = dict(payload)
        full_payload["tool_output"] = "".join(pending["chunks"])
        full_payload.pop("signal_payload_chunked", None)
        full_payload.pop("signal_type", None)
        self._pending_tool_result_chunks.pop(chunk_key, None)
        self._record_tool_result(full_payload)

    @workflow.run
    async def run(
        self,
        plan_dict: dict[str, Any],
        tenant_id: str,
        execution_id: str,
        initial_step_selection: dict[str, Any] | None = None,
        user_token: str | None = None,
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
                steps = [
                    s for s in self._hitl.all_steps if self._hitl.is_step_selected(s)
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
            tasks = []
            semaphore = asyncio.Semaphore(max_concurrent)
            tool_handler = ToolExecutionHandler(
                self, tenant_id, execution_id, semaphore
            )

            for step_dict in steps:
                _step_payload = dict(step_dict)
                if user_token:
                    # Carry the caller token through Temporal so activities can
                    # exchange it for MCP-compatible OIDC tokens at execution time.
                    _step_payload["_user_token"] = user_token
                task = asyncio.create_task(tool_handler.throttled_execute(_step_payload))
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
        if tool_result.get("signal_type") == "tool_result_chunk":
            self._handle_chunked_tool_result_signal(tool_result)
            return

        self._record_tool_result(tool_result)

    @workflow.query
    def get_events(
        self,
        after_event_index: int = -1,
        limit: int = QUERY_EVENT_BATCH_SIZE,
    ) -> list[dict[str, Any]]:
        """
        Query handler: return accumulated step events after the given index.

        The SSE stream helper polls this query every 2s to get new events
        and convert them to Server-Sent Events for the client.
        """
        start_index = max(after_event_index + 1, 0)
        batch_size = max(limit, 1)
        events = self._events[start_index:start_index + batch_size]
        return [self._compact_event_for_query(event) for event in events]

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

    @workflow.query
    def get_step_results(self) -> dict[str, dict[str, Any]]:
        """Query handler: return all step result dicts keyed by step_id."""
        return dict(self._step_result_dicts)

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
            "events": [self._compact_event_for_query(event) for event in self._events],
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

    @staticmethod
    def _truncate_text(value: str, max_chars: int) -> str:
        if len(value) <= max_chars:
            return value
        truncated_chars = len(value) - max_chars
        return f"{value[:max_chars]}\n...[truncated {truncated_chars} chars]"

    @classmethod
    def _compact_value_for_query(cls, value: Any, max_string_chars: int) -> Any:
        if isinstance(value, str):
            return cls._truncate_text(value, max_string_chars)
        if isinstance(value, list):
            return [cls._compact_value_for_query(item, max_string_chars) for item in value]
        if isinstance(value, dict):
            return {
                key: cls._compact_value_for_query(item, max_string_chars)
                for key, item in value.items()
            }
        return value

    @classmethod
    def _compact_event_for_query(cls, event: dict[str, Any]) -> dict[str, Any]:
        serialized = json.dumps(event, default=str, sort_keys=True)
        if len(serialized) <= QUERY_EVENT_MAX_CHARS:
            return event

        compact_event = cls._compact_value_for_query(event, QUERY_EVENT_STRING_MAX_CHARS)
        serialized = json.dumps(compact_event, default=str, sort_keys=True)
        if len(serialized) <= QUERY_EVENT_MAX_CHARS:
            return compact_event

        compact_result = compact_event.get("result")
        if isinstance(compact_result, dict):
            output = compact_result.get("output")
            if isinstance(output, str):
                compact_result["output"] = cls._truncate_text(output, 24000)
            metadata = compact_result.get("metadata")
            if isinstance(metadata, dict):
                compact_result["metadata"] = cls._compact_value_for_query(metadata, 4000)

        hitl_context = compact_event.get("hitl_context")
        if isinstance(hitl_context, dict):
            tool_output = hitl_context.get("tool_output")
            if isinstance(tool_output, str):
                hitl_context["tool_output"] = cls._truncate_text(tool_output, 24000)
            compact_event["hitl_context"] = cls._compact_value_for_query(hitl_context, 4000)

        step = compact_event.get("step")
        if isinstance(step, dict):
            compact_event["step"] = {
                "step_id": step.get("step_id"),
                "step_number": step.get("step_number"),
                "name": step.get("name"),
                "matched_agent_id": step.get("matched_agent_id"),
                "matched_agent_name": step.get("matched_agent_name"),
                "mcp_tool_name": step.get("mcp_tool_name"),
                "tool_chain": step.get("tool_chain"),
            }

        message = compact_event.get("message")
        if isinstance(message, str):
            compact_event["message"] = cls._truncate_text(message, 1000)

        serialized = json.dumps(compact_event, default=str, sort_keys=True)
        if len(serialized) <= QUERY_EVENT_MAX_CHARS:
            return compact_event

        return {
            "type": compact_event.get("type"),
            "timestamp": compact_event.get("timestamp"),
            "message": cls._truncate_text(str(compact_event.get("message") or ""), 500),
            "event_index": compact_event.get("event_index"),
            "step": compact_event.get("step"),
            "result": compact_event.get("result"),
            "hitl_context": compact_event.get("hitl_context"),
        }
