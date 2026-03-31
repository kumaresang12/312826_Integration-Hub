"""
Temporal Execution Stream Helper

Drop-in replacement for ExecutionStreamHelper that routes execution through
Temporal instead of the local in-process executor.

Same public interface:
    helper = TemporalExecutionStreamHelper(agent_resolver, tenant_config, tenant_id)
    async for sse_event in helper.execute_and_stream(matching_payload):
        yield sse_event

Internally:
1. Normalizes the plan (reuses PlanNormalizer)
2. Starts a Temporal workflow via TemporalClientWrapper
3. Polls the workflow's query handlers every 2s for new events
4. Converts events to SSE format (reuses existing formatting logic)
5. Yields SSE strings until the workflow completes
"""

import asyncio
import contextlib
import json
import logging
import os
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

# Ensure src dir is on path for imports
src_dir = Path(__file__).parent.parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from executor.event_formatter import format_step_event_as_sse  # noqa: E402
from executor.models import StepEvent  # noqa: E402
from executor.normalizer import PlanNormalizer  # noqa: E402
from executor.temporal.client import ExecutorTemporalClient  # noqa: E402
from helpers.event_builder import (  # noqa: E402
    EventBuilder,
    StepEventType as BuilderStepEventType,
)
from models.tenant_config import TenantConfig  # noqa: E402

logger = logging.getLogger(__name__)

# Default polling interval (ms) - configurable via EXECUTOR_SSE_POLL_INTERVAL_MS
DEFAULT_POLL_INTERVAL_MS = int(os.getenv("EXECUTOR_SSE_POLL_INTERVAL_MS", "2000"))


def _parse_step_number(raw: str | int) -> int | None:
    """Extract an integer step number from various input formats."""
    if isinstance(raw, int):
        return raw
    if not isinstance(raw, str) or not raw:
        return None
    if ":" in raw:
        with contextlib.suppress(ValueError, IndexError):
            return int(raw.split(":")[-1].strip())
    else:
        with contextlib.suppress(ValueError):
            return int(raw)
    return None


class TemporalExecutionStreamHelper:
    """
    Bridges Temporal workflow execution to SSE streaming.

    Same interface as ExecutionStreamHelper so it can be swapped in
    via the EXECUTOR_BACKEND toggle in JourneyBuilderService.
    """

    def __init__(
        self,
        tenant_config: TenantConfig,
        tenant_id: str,
        temporal_client: ExecutorTemporalClient | None = None,
        agent_resolver: Any = None,  # AgentResolver - deprecated, kept for backward compatibility
    ):
        """
        Initialize the Temporal execution stream helper.

        Args:
            tenant_config: Tenant configuration
            tenant_id: Tenant ID
            temporal_client: Optional pre-connected Temporal client wrapper
            agent_resolver: (Deprecated) Agent resolver - not used, Temporal activities handle resolution
        """
        self.agent_resolver = agent_resolver
        self.tenant_config = tenant_config
        self.tenant_id = tenant_id
        self.normalizer = PlanNormalizer()
        self.temporal_client = temporal_client
        self._poll_interval_s = DEFAULT_POLL_INTERVAL_MS / 1000.0
        # HITL: set after start_execution so the service layer can route signals
        self.last_workflow_id: str | None = None
        # Set True when a DAG discrepancy was detected and the workflow was NOT started
        self._hitl_intercepted: bool = False

    async def execute_and_stream(
        self,
        matching_payload: dict[str, Any],
        execution_id: str | None = None,
        step_selection: dict[str, Any] | None = None,
        presigned_url: str
        | None = None,  # accepted for interface parity; not used by Temporal path
    ) -> AsyncIterator[str]:
        """
        Execute a plan via Temporal and stream events as SSE in real-time.

        This is the main entry point, matching ExecutionStreamHelper's interface.

        Flow:
        1. Normalize the agent-matching payload into a plan
        2. Start a Temporal workflow
        3. Poll the workflow's query handlers for new events
        4. Convert events to SSE format and yield them
        5. Stop when workflow reaches a terminal state

        Args:
            matching_payload: Agent matching result payload
            execution_id: Optional execution ID
            presigned_url: Optional presigned URL (passed through to Temporal workflow args if set)

        Yields:
            SSE-formatted event strings
        """
        try:
            # 1. Normalize the plan (reuse existing normalizer - no change)
            logger.info("Normalizing agent-matching payload into execution plan")
            plan = self.normalizer.normalize(matching_payload)
            logger.info(f"Normalized plan: {len(plan.steps)} steps")

            # ── Pre-flight: HITL dependency discrepancy check ──────────────────
            # If the user selected a specific subset of steps and that subset has
            # unmet DAG dependencies, pause and show a structured choice card
            # instead of silently auto-expanding.
            if step_selection:
                discrepancy = self._check_selection_discrepancy(plan, step_selection)
                if discrepancy:
                    logger.info(
                        "HITL: step selection discrepancy — missing deps: %s",
                        [d["step_id"] for d in discrepancy["missing_deps"]],
                    )
                    self._hitl_intercepted = True
                    res_type = discrepancy.get("resolution_type", "missing_deps")
                    requested_names = ", ".join(s["name"] for s in discrepancy["requested_steps"])
                    missing_names = ", ".join(d["name"] for d in discrepancy["missing_deps"])
                    if res_type == "not_found":
                        content_msg = (
                            f"**Phase / step not found:** Could not find **{requested_names}** in this plan.\n\n"
                            "Please choose how to proceed:"
                        )
                    else:
                        content_msg = (
                            f"**Dependency check:** You selected **{requested_names}**, "
                            f"but it depends on **{missing_names}** which wasn't included.\n\n"
                            "Please choose how to proceed:"
                        )
                    content_event = {
                        "type": "content",
                        "content": content_msg,
                    }
                    yield f"data: {json.dumps(content_event)}\n\n"
                    hitl_event = {
                        "type": "hitl_awaiting_selection",
                        "message": "Step selection requires dependency resolution.",
                        "requested_steps": discrepancy["requested_steps"],
                        "missing_deps": discrepancy["missing_deps"],
                        "options": discrepancy["options"],
                        "resolution_type": res_type,
                        "available_phases": discrepancy.get("available_phases", []),
                    }
                    yield f"data: {json.dumps(hitl_event)}\n\n"
                    return
            # ──────────────────────────────────────────────────────────────────

            # 2. Serialize plan for Temporal (Pydantic → dict)
            # Aggressively trim agent_metadata per step to stay under Temporal's
            # 512 KB SDK warning limit and 4 MB gRPC hard limit.
            #
            # Keys kept — only what activities.py/_resolve_agent_from_metadata needs:
            #   agentId, agentName, agentType, provider  → ResolvedAgent identity
            #   runtime                                  → http_config + schemas used
            #                                              by _prepare_request_body /
            #                                              _extract_output_using_schema
            #   apiBase, apiEndpoint                     → legacy URL fallbacks
            #
            # Keys dropped:
            #   configJson        — large legacy blob; only used for temperature/
            #                       max_tokens in LiteLLM path (defaults are fine)
            #   skills            — not read during activity execution
            #   supportedInputModes / supportedOutputModes — not read during execution
            #   description       — not needed at runtime
            #   version, isActive — informational only
            _AGENT_META_KEEP = {
                "agentId", "agentName", "agentType", "provider",
                "runtime", "apiBase", "apiEndpoint",
            }
            for _step in plan.steps:
                if _step.agent_metadata:
                    _step.agent_metadata = {
                        k: v for k, v in _step.agent_metadata.items()
                        if k in _AGENT_META_KEEP
                    }
            plan_dict = plan.model_dump(mode="json")

            # 3. Ensure we have a connected Temporal client
            if not self.temporal_client or not self.temporal_client.is_connected:
                raise RuntimeError(
                    "Temporal client not connected. Ensure EXECUTOR_BACKEND=temporal "
                    "and Temporal server is running."
                )

            # 4. Start the workflow
            workflow_id = await self.temporal_client.start_execution(
                plan_dict=plan_dict,
                tenant_id=self.tenant_id,
                execution_id=execution_id,
                step_selection=step_selection,
            )
            # Expose for HITL signal routing in the service layer
            self.last_workflow_id = workflow_id

            logger.info(f"Temporal workflow started: {workflow_id}, polling for events...")

            # 5. Poll for events and stream as SSE
            last_event_index = 0
            terminal_states = {"success", "failed"}
            # Track consecutive query failures so we can distinguish a workflow
            # that is paused waiting for user input (queries fail transiently)
            # from a workflow that has died entirely.
            # After MAX_CONSECUTIVE_FAILURES we give up and end the stream.
            MAX_CONSECUTIVE_FAILURES = 20   # 20 × 2 s = 40 s of no response
            consecutive_failures = 0
            last_known_status = "running"

            while True:
                await asyncio.sleep(self._poll_interval_s)

                # Query for new events
                events = await self.temporal_client.query_events(workflow_id)

                if events is not None:
                    consecutive_failures = 0
                    # Yield only new events (events we haven't sent yet)
                    for event in events[last_event_index:]:
                        sse_str = self._format_event_as_sse(event)
                        if sse_str:
                            yield sse_str
                        last_event_index = event.get("event_index", last_event_index) + 1
                else:
                    consecutive_failures += 1
                    logger.debug(
                        f"Query failure {consecutive_failures}/{MAX_CONSECUTIVE_FAILURES} "
                        f"for {workflow_id} — workflow may be paused waiting for input"
                    )
                    if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                        logger.error(
                            f"Workflow {workflow_id} unreachable after "
                            f"{MAX_CONSECUTIVE_FAILURES} consecutive query failures — "
                            "ending stream"
                        )
                        break
                    # Keep polling — don't end the stream on transient query failures
                    continue

                # Check if workflow has reached a terminal state
                status = await self.temporal_client.query_status(workflow_id)
                current_status = status.get("status", last_known_status)
                if current_status not in ("unknown", ""):
                    last_known_status = current_status

                if last_known_status in terminal_states:
                    # One final poll to catch any remaining events
                    events = await self.temporal_client.query_events(workflow_id)
                    if events:
                        for event in events[last_event_index:]:
                            sse_str = self._format_event_as_sse(event)
                            if sse_str:
                                yield sse_str
                    break

        except Exception as e:
            logger.error(f"Temporal execution stream failed: {e}", exc_info=True)
            error_event = {
                "type": "execution_error",
                "error": str(e),
                "message": f"Temporal execution failed: {e!s}",
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    @staticmethod
    def _check_selection_discrepancy(
        plan: Any,
        step_selection: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        """
        Pre-flight DAG check: detect if any selected step has dependencies
        that were NOT included in the selection.

        Mirrors the phase-matching logic in JourneyExecutionWorkflow._resolve_selection
        so the pre-flight result is consistent with what the workflow would do.

        Returns a discrepancy dict with ``requested_steps``, ``missing_deps``, and
        ``options`` (suitable for the hitl_awaiting_selection SSE payload), or None
        if there is no discrepancy (safe to proceed with execution).
        """
        if not step_selection:
            return None

        steps = plan.steps  # list[NormalizedStep]
        step_by_id = {s.step_id: s for s in steps}
        all_step_ids = {s.step_id for s in steps}

        # Resolve selected step_ids (mirrors JourneyExecutionWorkflow._resolve_selection)
        selected_ids: set[str] = set(step_selection.get("step_ids") or [])
        phases = [str(p) for p in (step_selection.get("phases") or [])]
        if phases:
            for s in steps:
                step_phase = s.phase or ""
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
                        selected_ids.add(s.step_id)

        def _num(sid: str) -> str:
            return sid.replace("Step:", "").replace("Step", "").strip()

        # Also treat as not_found when step_ids were given but none match a real step ID
        matched_ids = {sid for sid in selected_ids if sid in step_by_id}
        if selected_ids and not matched_ids:
            selected_ids = set()  # force into the not_found branch below

        if not selected_ids:
            raw_phases = step_selection.get("phases") or []
            raw_step_ids = step_selection.get("step_ids") or []
            requested_label = ", ".join([str(p) for p in raw_phases] + [str(s) for s in raw_step_ids]) or "the requested selection"
            independent_steps = [s for s in steps if not s.depends_on]
            last_independent = independent_steps[-1] if independent_steps else None
            available_phases = sorted({s.phase for s in steps if s.phase})
            nf_options: list[dict[str, Any]] = []
            if last_independent:
                nf_options.append(
                    {
                        "label": f"Execute {last_independent.name} (last independent step)",
                        "message": f"execute step {_num(last_independent.step_id)}",
                        "variant": "primary",
                    }
                )
            nf_options.append(
                {
                    "label": "Execute entire journey",
                    "message": "execute all steps",
                    "variant": "secondary" if last_independent else "primary",
                }
            )
            return {
                "resolution_type": "not_found",
                "requested_steps": [{"step_id": "?", "name": requested_label}],
                "missing_deps": [],
                "options": nf_options,
                "available_phases": available_phases,
            }

        # Walk deps of every selected step; collect any dep NOT in selection
        missing_dep_ids: set[str] = set()
        for sid in selected_ids:
            step = step_by_id.get(sid)
            if not step:
                continue
            for dep_id in step.depends_on:
                if dep_id not in selected_ids and dep_id in all_step_ids:
                    missing_dep_ids.add(dep_id)

        if not missing_dep_ids:
            return None

        # Build human-readable payload (preserving plan ordering)
        requested_steps = [
            {"step_id": s.step_id, "name": s.name} for s in steps if s.step_id in selected_ids
        ]
        missing_deps = [
            {"step_id": s.step_id, "name": s.name, "phase": s.phase or ""}
            for s in steps
            if s.step_id in missing_dep_ids
        ]

        # Build a combined "execute step X and step Y" message covering both
        # the selected steps and their missing dependencies
        all_ids_ordered = [
            s.step_id for s in steps if s.step_id in (selected_ids | missing_dep_ids)
        ]

        combined_msg = "execute " + " and ".join(f"step {_num(sid)}" for sid in all_ids_ordered)
        missing_names = ", ".join(d["name"] for d in missing_deps)

        options = [
            {
                "label": f"Execute {missing_names} first, then continue",
                "message": combined_msg,
                "variant": "primary",
            },
            {
                "label": "Execute entire journey",
                "message": "execute all steps",
                "variant": "secondary",
            },
        ]
        return {
            "resolution_type": "missing_deps",
            "requested_steps": requested_steps,
            "missing_deps": missing_deps,
            "options": options,
        }

    def _format_event_as_sse(self, event: dict[str, Any]) -> str:
        """
        Format a workflow event dict as an SSE event string.

        Workflow events are stored as StepEvent.model_dump(mode='json') dicts.
        We reconstruct a StepEvent via model_validate and pass it to the shared
        event_formatter — producing byte-identical SSE to the local executor path.

        ``step_waiting_for_input`` events are intercepted here and emitted as a
        ``user_input_required`` SSE payload so the Canvas UI can render an
        input prompt box without knowing about Temporal internals.

        Args:
            event: Serialized StepEvent dict from workflow state (includes event_index)

        Returns:
            SSE-formatted event string
        """
        # ── Special handling: user-input gate pause ──────────────────────────
        event_type = event.get("type", "")
        if event_type == "step_waiting_for_input":
            hitl_ctx = event.get("hitl_context") or {}
            step = event.get("step") or {}
            user_input_event = {
                "type": "user_input_required",
                "step_id": hitl_ctx.get("step_id") or step.get("step_id"),
                "step_name": hitl_ctx.get("step_name") or step.get("name"),
                "prompt": hitl_ctx.get("prompt") or event.get("message", "Please provide input to continue."),
                "input_schema": hitl_ctx.get("input_schema"),       # None = free text
                "timestamp": event.get("timestamp"),
                # Also include as an assistant message so chat UI can display it
                "message": {
                    "role": "assistant",
                    "content": (
                        f"\u23f8\ufe0f **Step paused — input required**\n\n"
                        f"{hitl_ctx.get('prompt') or event.get('message', '')}\n\n"
                        "_Type your response and press Enter to continue execution._"
                    ),
                },
            }
            return f"data: {json.dumps(user_input_event)}\n\n"
        # ────────────────────────────────────────────────────────────────────

        try:
            step_event = StepEvent.model_validate(event)
            return format_step_event_as_sse(step_event, self.tenant_id)
        except Exception as e:
            logger.warning(f"Could not reconstruct StepEvent from event dict: {e}")
            # Fallback: emit the raw dict so nothing is silently dropped
            safe = {k: v for k, v in event.items() if k != "event_index"}
            return f"data: {json.dumps(safe)}\n\n"

    def _format_step_event_as_sse_UNUSED(
        self,
        event: dict[str, Any],
        event_type: str,
        timestamp: str | None,
        message: str | None,
        step: dict[str, Any],
    ) -> str:
        """Legacy step-level SSE formatter — superseded by event_formatter.py."""
        step_name = step.get("name", "Unknown Step")

        # Map event types
        step_event_type_mapping = {
            "step_started": BuilderStepEventType.STEP_STARTED,
            "step_completed": BuilderStepEventType.STEP_COMPLETED,
            "step_failed": BuilderStepEventType.STEP_FAILED,
        }

        builder_event_type = step_event_type_mapping.get(event_type)

        if builder_event_type:
            # Extract step number
            step_num = _parse_step_number(step.get("step_number", ""))

            result = event.get("result")

            # Build lifecycle event using EventBuilder (same as local executor)
            lifecycle_event = EventBuilder.create_step_event(
                step_name=step_name,
                event_type=builder_event_type,
                tenant_id=self.tenant_id,
                step_id=step.get("step_id"),
                step_number=step_num,
                agent_id=step.get("matched_agent_id"),
                agent_name=step.get("matched_agent_name"),
                output=result.get("output") if result else None,
                error=result.get("error") if result else None,
                duration_ms=result.get("duration_ms") if result else None,
            )

            # Add step info for backward compatibility
            lifecycle_event["step"] = {
                "step_id": step.get("step_id"),
                "step_number": step.get("step_number"),
                "name": step.get("name"),
                "matched_agent_id": step.get("matched_agent_id"),
                "matched_agent_name": step.get("matched_agent_name"),
            }

            # Add result info if available
            if result:
                lifecycle_event["result"] = {
                    "step_id": result.get("step_id"),
                    "status": result.get("status"),
                    "output": result.get("output"),
                    "error": result.get("error"),
                    "duration_ms": result.get("duration_ms"),
                    "agent_used": result.get("agent_used"),
                    "metadata": result.get("metadata", {}),
                }
                if result.get("structured_output"):
                    lifecycle_event["result"]["structured_output"] = result["structured_output"]
                    lifecycle_event["structured_output"] = result["structured_output"]
                if result.get("output"):
                    lifecycle_event["step_output"] = result["output"]

            return EventBuilder.format_as_sse(lifecycle_event)

        # Fallback for other step events
        event_data = {
            "type": event_type,
            "timestamp": timestamp,
            "message": message,
        }
        if step:
            event_data["step"] = {
                "step_id": step.get("step_id"),
                "step_number": step.get("step_number"),
                "name": step.get("name"),
                "matched_agent_id": step.get("matched_agent_id"),
                "matched_agent_name": step.get("matched_agent_name"),
            }
        return f"data: {json.dumps(event_data)}\n\n"
