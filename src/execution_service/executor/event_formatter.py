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
import sys
import uuid
from pathlib import Path
from typing import Any

# Shared modules (helpers) live in reinvention_ai_integration_hub
_ih_dir = str(
    Path(__file__).resolve().parent.parent.parent / "reinvention_ai_integration_hub"
)
if _ih_dir not in sys.path:
    sys.path.insert(0, _ih_dir)

from helpers.event_builder import (
    EventBuilder,
    StepEventType as BuilderStepEventType,
)
from utils.control_team_event_emitter import emit_control_team_event
from utils.locale import t as _t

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
    event_type = (
        event.type.value if isinstance(event.type, StepEventType) else event.type
    )
    ts = event.timestamp.isoformat() if event.timestamp else None

    # ── Journey-level events ───────────────────────────────────────────────

    if event_type == "execution_start":
        _locale = event.locale
        _translated_message = _t(
            "journey_lifecycle.journey_run_started",
            _locale,
            total_steps=event.total_steps or 0,
            max_concurrent=event.max_concurrent or 1,
        )
        lifecycle_event: dict[str, Any] = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_started",
            "eventMessage": _translated_message,
            "data": {
                "timestamp": ts,
                "message": _translated_message,
                "total_steps": event.total_steps or 0,
                "workflow_id": event.workflow_id or "",
            },
        }
        emit_control_team_event(lifecycle_event)
        return EventBuilder.format_as_sse(lifecycle_event)

    if event_type in ("execution_complete", "execution_failed"):
        completed = event_type == "execution_complete"
        _locale = event.locale
        _translated_message = _t(
            "journey_lifecycle.journey_run_completed" if completed else "journey_lifecycle.journey_run_failed",
            _locale,
        )
        event_data = {
            "timestamp": ts,
            "message": _translated_message,
            "status": "completed" if completed else "failed",
            "steps_completed": 0,
            "steps_failed": 0,
            "steps_skipped": 0,
            "total_steps": 0,
        }
        if event.execution_summary:
            event_data["steps_completed"] = event.execution_summary.get(
                "steps_completed", 0
            )
            event_data["steps_failed"] = event.execution_summary.get("steps_failed", 0)
            event_data["steps_skipped"] = event.execution_summary.get(
                "steps_skipped", 0
            )
            event_data["total_steps"] = event.execution_summary.get("total_steps", 0)

        lifecycle_event: dict[str, Any] = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_completed",
            "eventMessage": _translated_message,
            "data": event_data,
        }
        emit_control_team_event(lifecycle_event)
        return EventBuilder.format_as_sse(lifecycle_event)

    # ── Manual pause / resume events ──────────────────────────────────────

    if event_type == "execution_paused":
        hitl_ctx = event.hitl_context or {}
        lifecycle_event: dict[str, Any] = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_paused",
            "eventMessage": "journey_lifecycle.Journey_paused_manually",
            "data": {
                "timestamp": ts,
                "message": event.message,
                "pause_type": hitl_ctx.get("pause_type", "manual"),
                "next_step_id": hitl_ctx.get("next_step_id"),
                "next_step_name": hitl_ctx.get("next_step_name"),
            },
        }
        emit_control_team_event(lifecycle_event)
        return EventBuilder.format_as_sse(lifecycle_event)

    if event_type == "execution_resumed":
        lifecycle_event: dict[str, Any] = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_resumed",
            "eventMessage": "journey_lifecycle.journey_resumed",
            "data": {
                "timestamp": ts,
                "message": event.message,
            },
        }
        emit_control_team_event(lifecycle_event)
        return EventBuilder.format_as_sse(lifecycle_event)

    # ── HITL events ────────────────────────────────────────────

    if event_type == "execution_awaiting_selection":
        # Sent once at workflow start during the 30 s selection window.
        # Canvas renders a phase/step selection UI and sends the user's choice
        # back as a chat message which is picked up by detect_selection_intent().
        hitl_ctx = event.hitl_context or {}
        event_data = {
            "type": "event",
            "eventName": "HITL_request",
            "input_type": "execution_awaiting_selection",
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
        return f"data: {json.dumps(event_data)}\n\n"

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
            "type": "event",
            "eventName": "HITL_request",
            "input_type": "step_awaiting_approval",
            "timestamp": ts,
            "message": event.message,
            "step": step_info,
            "approval_mode": hitl_ctx.get("approval_mode"),
            "prompt": hitl_ctx.get("prompt"),
            "timeout_hours": hitl_ctx.get("timeout_hours", 24),
        }
        return f"data: {json.dumps(event_data)}\n\n"

    # ── Tool-level HITL events ─────────────────────────────────────────────

    _TOOL_HITL_EVENT_TYPES = {
        "tool_awaiting_list_selection",
        "tool_awaiting_missing_input",
        "tool_awaiting_file_upload",
        "tool_awaiting_conversational",
        "tool_awaiting_approval",
        "tool_awaiting_failure_action",
        "tool_awaiting_async_agent",
    }

    if event_type in _TOOL_HITL_EVENT_TYPES:
        hitl_ctx = event.hitl_context or {}
        step_info = None
        if event.step:
            step_info = {
                "step_id": event.step.step_id,
                "step_number": event.step.step_number,
                "name": event.step.name,
            }
        event_data: dict[str, Any] = {
            "type": "event",
            "eventName": "HITL_request",
            "input_type": event_type,
            "timestamp": ts,
            "message": event.message,
            "step": step_info,
            "scenario": hitl_ctx.get("scenario", ""),
            "tool_name": hitl_ctx.get("tool_name", ""),
            "tool_index": hitl_ctx.get("tool_index"),
        }
        # Scenario-specific fields
        if event_type == "tool_awaiting_list_selection":
            event_data["items"] = hitl_ctx.get("items", [])
            event_data["total_items"] = hitl_ctx.get("total_items", 0)
        elif event_type == "tool_awaiting_missing_input":
            event_data["missing_params"] = hitl_ctx.get("missing_params", [])
        elif event_type == "tool_awaiting_file_upload":
            event_data["file_params"] = hitl_ctx.get("file_params", [])
        elif event_type == "tool_awaiting_conversational":
            event_data["prompt"] = hitl_ctx.get("prompt", "")
        elif event_type == "tool_awaiting_approval":
            event_data["approval_mode"] = hitl_ctx.get("approval_mode", "pre")
            event_data["timeout_hours"] = hitl_ctx.get("timeout_hours", 24)
        elif event_type == "tool_awaiting_failure_action":
            event_data["error"] = hitl_ctx.get("error", "")
            event_data["options"] = hitl_ctx.get("options", ["retry", "skip", "abort"])
        elif event_type == "tool_awaiting_async_agent":
            event_data["agent_response"] = hitl_ctx.get("agent_response", "")
            event_data["agent_id"] = hitl_ctx.get("agent_id", "")
            event_data["options"] = hitl_ctx.get("options", ["resume", "reject"])
        return f"data: {json.dumps(event_data)}\n\n"

    # ── Per-tool real-time result event ────────────────────────────────────

    if event_type == "tool_result":
        tr = event.hitl_context or {}
        step_info = None
        if event.step:
            step_info = {
                "step_id": event.step.step_id,
                "step_number": event.step.step_number,
                "name": event.step.name,
            }
        event_data = {
            "type": "event",
            "eventName": "tool_result",
            "timestamp": ts,
            "message": event.message,
            "step": step_info,
            "tool_name": tr.get("tool_name", ""),
            "tool_index": tr.get("tool_index", 0),
            "total_tools": tr.get("total_tools", 1),
            "tool_output": tr.get("tool_output", ""),
            "tool_status": tr.get("tool_status", "success"),
        }
        if tr.get("image_url"):
            event_data["image_url"] = tr["image_url"]
        return f"data: {json.dumps(event_data)}\n\n"

    # ── Step-level events ──────────────────────────────────────────────────

    if event.step:
        step = event.step
        builder_event_type = _STEP_EVENT_TYPE_MAP.get(event_type)

        if builder_event_type:
            step_num = _parse_step_number(getattr(step, "step_number", None))

            # Derive a deterministic session_id from step identity so that
            # both the POST (real-time) and GET (replay) paths produce the
            # same value for the same step event.
            deterministic_session_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_DNS,
                    f"{tenant_id}:{step.step_id}:{event_type}",
                )
            )

            # Use the StepEvent's execution timestamp (preserved in Temporal)
            # rather than time.time() so replayed events show when the step
            # actually ran, not when the formatter was called.
            original_timestamp = (
                event.timestamp.timestamp() if event.timestamp else None
            )

            lifecycle_event = EventBuilder.create_step_event(
                step_name=step.name,
                event_type=builder_event_type,
                tenant_id=tenant_id,
                step_id=step.step_id,
                step_number=step_num,
                agent_id=step.matched_agent_id,
                agent_name=step.matched_agent_name,
                session_id=deterministic_session_id,
                output=event.result.output if event.result else None,
                error=event.result.error if event.result else None,
                duration_ms=event.result.duration_ms if event.result else None,
            )

            # Override the freshly-generated metadata timestamp with the
            # original execution timestamp preserved in the StepEvent.
            if original_timestamp and "data" in lifecycle_event:
                metadata = lifecycle_event["data"].get("metadata")
                if isinstance(metadata, dict):
                    metadata["timestamp"] = original_timestamp

            # Backward-compatible `step` sub-object
            lifecycle_event["step"] = {
                "step_id": step.step_id,
                "step_number": step.step_number,
                "name": step.name,
                "step_description": step.description,
                "matched_agent_id": step.matched_agent_id,
                "matched_agent_name": step.matched_agent_name,
                "mcp_tool_name": getattr(step, "mcp_tool_name", None),
                "tool_chain": getattr(step, "tool_chain", None) or None,
            }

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
                    "output_data": event.result.output_data or {},
                    "duration_ms": event.result.duration_ms,
                    "agent_used": event.result.agent_used,
                    "model": event.result.agent_used,
                    "metadata": event.result.metadata,
                }
                if event.result.output:
                    lifecycle_event["step_output"] = event.result.output
                # Promote image_url from metadata to top-level for UI consumption
                image_url = (event.result.metadata or {}).get("image_url")
                if image_url:
                    lifecycle_event["image_url"] = image_url
                # Additive verbose flag: when the full agent response is stored
                # externally (MinIO stream-collect or agent self-upload), expose
                # the marker + presigned URL so the UI fetches it on demand.
                # Purely additive - no existing SSE field is changed.
                verbose_info = (event.result.metadata or {}).get(
                    "verbose"
                ) or getattr(event.result, "verbose", None)
                if verbose_info:
                    lifecycle_event["verbose"] = verbose_info

            emit_control_team_event(lifecycle_event)
            return EventBuilder.format_as_sse(lifecycle_event)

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
            "mcp_tool_name": getattr(event.step, "mcp_tool_name", None),
            "tool_chain": getattr(event.step, "tool_chain", None) or None,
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
            "output_data": event.result.output_data or {},
            "duration_ms": event.result.duration_ms,
            "agent_used": event.result.agent_used,
            "metadata": event.result.metadata,
        }
        if event.result.output:
            event_data["step_output"] = event.result.output

    return f"data: {json.dumps(event_data)}\n\n"
