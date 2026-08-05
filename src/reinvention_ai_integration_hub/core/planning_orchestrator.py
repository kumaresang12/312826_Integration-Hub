"""
PlanningOrchestrator — Agent Activity Event Coordinator.

Replaces the old LLM-plan-generation orchestrator.  The conversational flow
(context gathering, step building, approval) is now driven entirely by
journey_builder.md.  This class is responsible for:

  1. Building properly-shaped agent_activity SSE events using the flat
     event schema (type: "event", eventName, eventStatus, eventMessage, data).
  2. Providing helpers that journey_builder_service.py calls at each stage
     transition to emit the correct event.

It does NOT call any LLM.  The plan comes from journey_builder.md's
EXECUTION_PAYLOAD produced inside the conversation.

See skills/planning_orchestrator.md for the full event lifecycle spec.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from utils.locale import event_message_key, event_status_key, translate_event_message

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# eventStatus labels — lifecycle phases (flat, no parent/child hierarchy)
# ---------------------------------------------------------------------------

EVENT_STATUS_THINKING = "Thinking"
EVENT_STATUS_PLANNING = "Planning"
EVENT_STATUS_AWAITING_REVIEW = "Awaiting Review"
EVENT_STATUS_PLAN_APPROVED = "Plan Approved"
EVENT_STATUS_EXECUTING = "Executing"
EVENT_STATUS_COMPLETE = "Complete"

# data.status values — granular lifecycle within each eventStatus
STATUS_STARTED = "started"
STATUS_IN_PROGRESS = "in_progress"
STATUS_COMPLETED = "completed"

# ---------------------------------------------------------------------------
# Fixed eventMessage labels — emit stable i18n keys so Canvas can localize.
# ---------------------------------------------------------------------------

MSG_CONTEXT_GATHERING = "agent_activity.context_gathering"
MSG_CONTEXT_GATHERED = "agent_activity.context_gathered"
MSG_REFINING = "agent_activity.refining"
MSG_DESIGNING_JOURNEY = "agent_activity.designing_journey"
MSG_PLAN_READY = "agent_activity.plan_ready"
MSG_REVIEWING = "agent_activity.reviewing"
MSG_APPROVED = "agent_activity.approved"
MSG_EXECUTING = "agent_activity.executing"
MSG_EXECUTED = "agent_activity.executed"
MSG_COMPLETE = "agent_activity.complete"
MSG_REVIEW_PLAN = "agent_activity.review_plan"

# Progress/status phase labels — emitted as stable keys for Canvas to translate
# client-side. These are NOT translated server-side.
_PROGRESS_KEYS: set[str] = {
    MSG_CONTEXT_GATHERING,
    MSG_CONTEXT_GATHERED,
    MSG_REFINING,
    MSG_DESIGNING_JOURNEY,
    MSG_PLAN_READY,
    MSG_REVIEWING,
    MSG_APPROVED,
    MSG_EXECUTING,
    MSG_EXECUTED,
    MSG_COMPLETE,
    MSG_REVIEW_PLAN,
}


# ---------------------------------------------------------------------------
# Exceptions (kept for backward compatibility with PlanningService imports)
# ---------------------------------------------------------------------------


class PlanningFailedError(Exception):
    """Raised when planning cannot complete."""

    def __init__(self, reason: str, last_plan: Any | None = None):
        self.reason = reason
        self.last_plan = last_plan
        super().__init__(reason)


# ---------------------------------------------------------------------------
# Event builder
# ---------------------------------------------------------------------------


def build_agent_activity_event(
    event_status: str,
    event_message: str = "",
    status: str = STATUS_STARTED,
    workflow_id: str | None = None,
    extra_data: dict[str, Any] | None = None,
    locale: str | None = None,  # noqa: ARG001 — kept for API compat
) -> dict[str, Any]:
    """
    Build a single agent_activity SSE event dict using the flat schema.

    This is the canonical event shape emitted to the frontend.
    See skills/planning_orchestrator.md for the full spec.
    """
    data: dict[str, Any] = {
        "workflow_id": workflow_id,
        "timestamp": datetime.utcnow().isoformat(),
        "status": status,
    }
    if extra_data:
        data.update(extra_data)

    # All event labels are emitted as stable keys — Canvas translates them
    # client-side. No server-side translation for eventMessage.
    translated_message = event_message

    event: dict[str, Any] = {
        "type": "event",
        "eventName": "agent_activity",
        "eventStatus": event_status,
        "eventMessage": translated_message,
        "data": data,
    }
    # Additive i18n keys kept for backward compatibility (Canvas may still use them).
    _msg_key = event_message_key(event_message)
    if _msg_key:
        event["eventMessageKey"] = _msg_key
    _status_key = event_status_key(event_status)
    if _status_key:
        event["eventStatusKey"] = _status_key
    return event


def format_sse(event: dict[str, Any]) -> str:
    """Wrap an event dict as an SSE data line ready to yield."""
    return f"data: {json.dumps(event)}\n\n"


# ---------------------------------------------------------------------------
# Convenience emitter class
# ---------------------------------------------------------------------------


class AgentActivityEmitter:
    """
    Stateful emitter that tracks the current workflow_id and provides
    one-liner methods for every lifecycle phase defined in the event spec.

    Each method emits a flat event with:
      type: "event", eventName: "agent_activity",
      eventStatus: <lifecycle label>, eventMessage: <text>,
      data: { workflow_id, timestamp, status, ... }

    Usage in journey_builder_service.py:
        emitter = AgentActivityEmitter(workflow_id=wf.id)
        yield emitter.thinking_started()
        yield emitter.thinking_in_progress("Got it — client is HDFC Bank")
        yield emitter.thinking_completed()
        yield emitter.planning_started()
        yield emitter.planning_completed(total_steps=5, execution_payload=ep)
        yield emitter.awaiting_review_started()
        yield emitter.plan_approved()
        yield emitter.executing_started(total_steps=5)
        yield emitter.executing_step_started(step_number=1, step_name="...")
        yield emitter.executing_step_completed(step_number=1)
        yield emitter.executing_completed(total_steps=5)
        yield emitter.journey_complete()
    """

    def __init__(self, workflow_id: str | None = None, locale: str | None = None):
        self.workflow_id = workflow_id
        self.locale = locale

    def set_workflow_id(self, workflow_id: str) -> None:
        self.workflow_id = workflow_id

    # -- Thinking ----------------------------------------------------------

    def thinking_started(self, message: str = MSG_CONTEXT_GATHERING) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_THINKING,
                event_message=message,
                status=STATUS_STARTED,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )

    def thinking_in_progress(self, message: str = MSG_CONTEXT_GATHERING) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_THINKING,
                event_message=message,
                status=STATUS_IN_PROGRESS,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )

    def thinking_completed(self, message: str = MSG_CONTEXT_GATHERED) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_THINKING,
                event_message=message,
                status=STATUS_COMPLETED,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )

    # -- Planning ----------------------------------------------------------

    def planning_started(self, message: str = MSG_DESIGNING_JOURNEY) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_PLANNING,
                event_message=translate_event_message(message, self.locale) or message,
                status=STATUS_STARTED,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )

    def planning_in_progress(
        self,
        message: str = MSG_REFINING,
        step_name: str | None = None,
    ) -> str:
        extra: dict[str, Any] = {}
        if step_name:
            extra["step_name"] = step_name
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_PLANNING,
                event_message=message,
                status=STATUS_IN_PROGRESS,
                workflow_id=self.workflow_id,
                extra_data=extra or None,
                locale=self.locale,
            )
        )

    def planning_completed(
        self,
        message: str = MSG_PLAN_READY,
        total_steps: int = 0,
        execution_payload: dict | None = None,
    ) -> str:
        extra: dict[str, Any] = {"total_steps": total_steps}
        if execution_payload is not None:
            extra["execution_payload"] = execution_payload
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_PLANNING,
                event_message=message,
                status=STATUS_COMPLETED,
                workflow_id=self.workflow_id,
                extra_data=extra,
                locale=self.locale,
            )
        )

    # -- Awaiting Review ---------------------------------------------------

    def awaiting_review_started(self, message: str = MSG_REVIEW_PLAN) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_AWAITING_REVIEW,
                event_message=translate_event_message(message, self.locale) or message,
                status=STATUS_STARTED,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )

    # -- Plan Approved -----------------------------------------------------

    def plan_approved(self, message: str = MSG_APPROVED) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_PLAN_APPROVED,
                event_message=message,
                status=STATUS_COMPLETED,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )

    # -- Executing ---------------------------------------------------------

    def executing_started(
        self, message: str = MSG_EXECUTING, total_steps: int = 0
    ) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_EXECUTING,
                event_message=message,
                status=STATUS_STARTED,
                workflow_id=self.workflow_id,
                extra_data={"total_steps": total_steps},
                locale=self.locale,
            )
        )

    def executing_step_started(
        self, step_number: int, step_name: str, message: str = MSG_EXECUTING
    ) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_EXECUTING,
                event_message=message,
                status=STATUS_IN_PROGRESS,
                workflow_id=self.workflow_id,
                extra_data={
                    "step_number": step_number,
                    "step_name": step_name,
                },
                locale=self.locale,
            )
        )

    def executing_step_completed(
        self, step_number: int, step_name: str = "", message: str = MSG_EXECUTING
    ) -> str:
        extra: dict[str, Any] = {"step_number": step_number}
        if step_name:
            extra["step_name"] = step_name
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_EXECUTING,
                event_message=message,
                status=STATUS_IN_PROGRESS,
                workflow_id=self.workflow_id,
                extra_data=extra,
                locale=self.locale,
            )
        )

    def executing_completed(
        self, message: str = MSG_EXECUTED, total_steps: int = 0
    ) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_EXECUTING,
                event_message=message,
                status=STATUS_COMPLETED,
                workflow_id=self.workflow_id,
                extra_data={"total_steps": total_steps},
                locale=self.locale,
            )
        )

    # -- Journey Complete --------------------------------------------------

    def journey_complete(self, message: str = MSG_COMPLETE) -> str:
        return format_sse(
            build_agent_activity_event(
                event_status=EVENT_STATUS_COMPLETE,
                event_message=message,
                status=STATUS_COMPLETED,
                workflow_id=self.workflow_id,
                locale=self.locale,
            )
        )
