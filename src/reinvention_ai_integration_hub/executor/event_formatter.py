"""
Shared SSE Event Formatter

Converts StepEvent Pydantic objects to SSE strings in a canonical format.
Used by both ExecutionOrchestrator (local) and TemporalExecutionStreamHelper
(Temporal) so both backends produce identical SSE wire format.

Both local and Temporal execution paths go through format_step_event_as_sse().
The Temporal path reconstructs StepEvent from the serialized dict stored in
workflow state before calling here.
"""

import contextlib
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Ensure src dir is on path when this module is loaded standalone
src_dir = Path(__file__).parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from helpers.event_builder import (
    EventBuilder,
    StepEventType as BuilderStepEventType,
)

from .models import ExecutionStatus, StepEvent, StepEventType


def _parse_step_number(raw: str | int | None) -> int | None:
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


# Maps StepEventType string values → EventBuilder step event types
_STEP_EVENT_TYPE_MAP: dict[str, BuilderStepEventType] = {
    "step_started": BuilderStepEventType.STEP_STARTED,
    "step_completed": BuilderStepEventType.STEP_COMPLETED,
    "step_failed": BuilderStepEventType.STEP_FAILED,
    "step_skipped": BuilderStepEventType.STEP_SKIPPED,
}


def format_step_event_as_sse(event: StepEvent, tenant_id: str) -> str:
    """
    Format a StepEvent as an SSE event string.

    Canonical formatter shared by both local (ExecutionOrchestrator) and
    Temporal (TemporalExecutionStreamHelper) execution paths.
    Produces identical SSE wire format regardless of backend.

    Args:
        event: StepEvent Pydantic object
        tenant_id: Tenant identifier (used by EventBuilder for metadata)

    Returns:
        SSE-formatted event string (e.g., "data: {...}\\n\\n")
    """
    event_type = event.type.value if isinstance(event.type, StepEventType) else event.type
    ts = event.timestamp.isoformat() if event.timestamp else None

    # ── Journey-level events ───────────────────────────────────────────────

    if event_type == "execution_start":
        lifecycle_event: dict[str, Any] = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_started",
            "eventMessage": event.message or "Journey Run Started",
            "data": {
                "timestamp": ts,
                "message": event.message,
                "total_steps": event.total_steps or 0,
                "workflow_id": event.workflow_id or "",
            },
        }
        logger.info(
            "SSE emit: journey_lifecycle/journey_run_started | workflow_id=%s total_steps=%s",
            event.workflow_id,
            event.total_steps,
        )
        return EventBuilder.format_as_sse(lifecycle_event)

    if event_type in ("execution_complete", "execution_failed"):
        completed = event_type == "execution_complete"
        event_data = {
            "timestamp": ts,
            "message": event.message,
            "status": "completed" if completed else "failed",
            "steps_completed": 0,
            "steps_failed": 0,
            "steps_skipped": 0,
            "total_steps": 0,
        }
        if event.execution_summary:
            event_data["steps_completed"] = event.execution_summary.get("steps_completed", 0)
            event_data["steps_failed"] = event.execution_summary.get("steps_failed", 0)
            event_data["steps_skipped"] = event.execution_summary.get("steps_skipped", 0)
            event_data["total_steps"] = event.execution_summary.get("total_steps", 0)
            event_data["cumulative_completed_count"] = event.execution_summary.get("cumulative_completed_count", 0)

        lifecycle_event: dict[str, Any] = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_completed",
            "eventMessage": event.message or "Journey Run Completed",
            "data": event_data,
        }
        logger.info(
            "SSE emit: journey_lifecycle/journey_run_completed | status=%s steps_completed=%s "
            "steps_failed=%s steps_skipped=%s total_steps=%s",
            event_data.get("status"),
            event_data.get("steps_completed"),
            event_data.get("steps_failed"),
            event_data.get("steps_skipped"),
            event_data.get("total_steps"),
        )
        return EventBuilder.format_as_sse(lifecycle_event)

    # ── HITL events ────────────────────────────────────────────────────────

    if event_type == "execution_awaiting_selection":
        # Sent once at workflow start during the 30 s selection window.
        # Canvas renders a phase/step selection UI and sends the user's choice
        # back as a chat message which is picked up by detect_selection_intent().
        hitl_ctx = event.hitl_context or {}
        event_data = {
            "type": "hitl_awaiting_selection",
            "timestamp": ts,
            "message": event.message,
            "phases": hitl_ctx.get("phases", []),
            "timeout_seconds": hitl_ctx.get("timeout_seconds", 30),
            # DAG discrepancy context (populated when stream_helper detects unmet deps)
            "requested_steps": hitl_ctx.get("requested_steps", []),
            "missing_deps": hitl_ctx.get("missing_deps", []),
            "options": hitl_ctx.get("options", []),
            "resolution_type": hitl_ctx.get("resolution_type", ""),
            "available_phases": hitl_ctx.get("available_phases", []),
        }
        logger.info(
            "SSE emit: hitl_awaiting_selection | phases=%s timeout_seconds=%s resolution_type=%s",
            len(hitl_ctx.get("phases", [])),
            hitl_ctx.get("timeout_seconds", 30),
            hitl_ctx.get("resolution_type", ""),
        )
        return f"data: {json.dumps(event_data)}\n\n"

    if event_type == "execution_dep_info":
        # Emitted when the user requested a subset of steps and the workflow
        # auto-expanded the selection to include transitive dependencies.
        # Surfaced as a content message so the user sees the dep notice in chat
        # before step events start streaming.
        hitl_ctx = event.hitl_context or {}
        auto_added = hitl_ctx.get("auto_added_deps", [])
        dep_info_data = {
            "type": "dep_info",
            "timestamp": ts,
            "message": event.message,
            "requested_steps": hitl_ctx.get("requested_steps", []),
            "auto_added_deps": auto_added,
        }
        logger.info(
            "SSE emit: execution_dep_info | auto_added=%s",
            [d.get("step_id") if isinstance(d, dict) else d for d in auto_added],
        )
        # Emit as two SSE frames: a structured dep_info event for the frontend
        # and a plain content chunk so it also appears in the chat transcript.
        content_sse = f"data: {json.dumps({'type': 'content', 'content': event.message or ''})}\n\n"
        info_sse = f"data: {json.dumps(dep_info_data)}\n\n"
        return content_sse + info_sse

    if event_type == "step_awaiting_approval":
        # Sent when a step is paused mid-execution for human sign-off.
        # Canvas renders an approve/reject UI; the user's response is detected
        # by detect_step_decision_intent() and forwarded as a signal.
        hitl_ctx = event.hitl_context or {}
        step_info = None
        if event.step:
            step_info = {
                "step_id": event.step.step_id,
                "step_number": event.step.step_number,
                "name": event.step.name,
            }
        event_data = {
            "type": "hitl_step_awaiting_approval",
            "timestamp": ts,
            "message": event.message,
            "step": step_info,
            "approval_mode": hitl_ctx.get("approval_mode"),
            "prompt": hitl_ctx.get("prompt"),
            "timeout_hours": hitl_ctx.get("timeout_hours", 24),
        }
        logger.info(
            "SSE emit: hitl_step_awaiting_approval | step_id=%s step_name=%s "
            "approval_mode=%s timeout_hours=%s",
            event.step.step_id if event.step else None,
            event.step.name if event.step else None,
            hitl_ctx.get("approval_mode"),
            hitl_ctx.get("timeout_hours", 24),
        )
        return f"data: {json.dumps(event_data)}\n\n"

    # ── Step-level events ──────────────────────────────────────────────────

    if event.step:
        step = event.step
        builder_event_type = _STEP_EVENT_TYPE_MAP.get(event_type)

        if builder_event_type:
            step_num = _parse_step_number(getattr(step, "step_number", None))

            lifecycle_event = EventBuilder.create_step_event(
                step_name=step.name,
                event_type=builder_event_type,
                tenant_id=tenant_id,
                step_id=step.step_id,
                step_number=step_num,
                agent_id=step.matched_agent_id,
                agent_name=step.matched_agent_name,
                output=event.result.output if event.result else None,
                error=event.result.error if event.result else None,
                duration_ms=event.result.duration_ms if event.result else None,
            )

            # Backward-compatible `step` sub-object
            lifecycle_event["step"] = {
                "step_id": step.step_id,
                "step_number": step.step_number,
                "name": step.name,
                "matched_agent_id": step.matched_agent_id,
                "matched_agent_name": step.matched_agent_name,
            }

            # For failed steps: surface the error reason in eventMessage so the
            # frontend/UI board can display it directly without parsing data.error.
            if event_type == "step_failed":
                _err_brief = ""
                if event.result and event.result.error:
                    _err_brief = event.result.error[:150]
                elif event.message:
                    _err_brief = event.message[:150]
                lifecycle_event["eventMessage"] = (
                    f"Step {step_num or step.step_id} ({step.name}): failed"
                    + (f" — {_err_brief}" if _err_brief else "")
                )
                # Always include a top-level `error` field for easy frontend access
                lifecycle_event["error"] = _err_brief or "Step execution failed"

            # Result sub-object + convenience `step_output` field
            if event.result:
                result_status = (
                    event.result.status.value
                    if isinstance(event.result.status, ExecutionStatus)
                    else event.result.status
                )
                lifecycle_event["result"] = {
                    "step_id": event.result.step_id,
                    "status": result_status,
                    "output": event.result.output,
                    "error": event.result.error,
                    "duration_ms": event.result.duration_ms,
                    "agent_used": event.result.agent_used,
                    "metadata": event.result.metadata,
                }
                if event.result.output:
                    # Only orchestrator-001 (universal_provider / Polymorphic Agent) returns
                    # a combined JSON envelope {"html_content": ..., "md_content": ...}.
                    # Framework agents (devops11) return plain MD strings.
                    # For orchestrator-001: extract both fields, and set step_output to
                    # md_content so the frontend receives consistent plain-text for storage
                    # while html_content is available separately for rich rendering.
                    if step.matched_agent_id == "orchestrator-001":
                        try:
                            _parsed = json.loads(event.result.output)
                            if isinstance(_parsed, dict):
                                _md = _parsed.get("md_content", "")
                                _html = _parsed.get("html_content", "")
                                lifecycle_event["step_output"] = _md or _html
                                if _md:
                                    lifecycle_event["md_content"] = _md
                                if _html:
                                    lifecycle_event["html_content"] = _html
                        except (json.JSONDecodeError, TypeError):
                            lifecycle_event["step_output"] = event.result.output
                    else:
                        lifecycle_event["step_output"] = event.result.output

            logger.info(
                "SSE emit: %s | step_id=%s step_number=%s step_name=%s "
                "agent=%s duration_ms=%s",
                event_type,
                step.step_id,
                step.step_number,
                step.name,
                step.matched_agent_name,
                event.result.duration_ms if event.result else None,
            )

            # ── Execution-phase reasoning_content hints ────────────────────
            # When the thinking panel is active, emit a brief human-readable
            # line immediately before the step event so the panel stays live
            # during execution without any extra LLM calls.
            _thinking_sse = ""
            if os.getenv("IH_EXTENDED_THINKING_DISPLAY", "") == "summarized":
                # step_num is already the parsed integer (e.g. 1, 2, 3)
                _step_label = f"Step {step_num}" if step_num else str(step.step_number or "Step")
                _agent_label = step.matched_agent_name or step.matched_agent_id or "assigned agent"
                if event_type == "step_started":
                    _hint = f"Executing {_step_label} — {step.name} with {_agent_label}..."
                elif event_type == "step_completed" and event.result:
                    _dur = event.result.duration_ms
                    _dur_str = f" in {_dur / 1000:.1f}s" if _dur else ""
                    _output_preview = ""
                    if event.result.output:
                        # Strip markdown headers and collapse whitespace so the
                        # preview reads as a plain prose fragment in the UI
                        _lines = [
                            l for l in event.result.output.splitlines()
                            if l.strip() and not l.strip().startswith("#")
                        ]
                        _clean = " ".join(" ".join(_lines).split())
                        _raw = _clean[:120]
                        if len(_clean) > 120:
                            _raw = _raw.rsplit(" ", 1)[0]
                        if _raw:
                            _output_preview = f" — {_raw}..."
                    _hint = f"{_step_label} complete{_dur_str}{_output_preview}"
                elif event_type == "step_failed":
                    _err = (event.result.error or "unknown error") if event.result else "unknown error"
                    _hint = f"{_step_label} — {step.name} encountered an issue: {_err[:80]}"
                else:
                    _hint = ""
                if _hint:
                    _thinking_event = json.dumps({"type": "reasoning_content", "content": _hint + "\n"})
                    _thinking_sse = f"data: {_thinking_event}\n\n"

            return _thinking_sse + EventBuilder.format_as_sse(lifecycle_event)

    # ── Fallback for unrecognized / journal events ─────────────────────────

    event_data = {
        "type": event_type,
        "timestamp": ts,
        "message": event.message,
    }

    if event.step:
        event_data["step"] = {
            "step_id": event.step.step_id,
            "step_number": event.step.step_number,
            "name": event.step.name,
            "matched_agent_id": event.step.matched_agent_id,
            "matched_agent_name": event.step.matched_agent_name,
        }

    if event.result:
        result_status = (
            event.result.status.value
            if isinstance(event.result.status, ExecutionStatus)
            else event.result.status
        )
        event_data["result"] = {
            "step_id": event.result.step_id,
            "status": result_status,
            "output": event.result.output,
            "error": event.result.error,
            "duration_ms": event.result.duration_ms,
            "agent_used": event.result.agent_used,
            "metadata": event.result.metadata,
        }
        if event.result.output:
            event_data["step_output"] = event.result.output

    logger.info(
        "SSE emit: %s (fallback) | message=%s",
        event_type,
        event.message,
    )
    return f"data: {json.dumps(event_data)}\n\n"
