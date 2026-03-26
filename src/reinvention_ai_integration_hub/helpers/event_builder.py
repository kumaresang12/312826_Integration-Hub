"""
Event Builder - Centralized event management for journey execution lifecycle
Provides consistent event structure for UI consumption with intelligent event handling
"""

import time
from enum import Enum
from typing import Any

from helpers.metadata_builder import MetadataBuilder


class JourneyEventType(str, Enum):
    """Journey-level lifecycle events"""

    JOURNEY_CREATED = "journey_created"
    JOURNEY_RUN_STARTED = "journey_run_started"
    JOURNEY_RUN_COMPLETED = "journey_run_completed"
    JOURNEY_RUN_FAILED = "journey_run_failed"
    JOURNEY_CANCELLED = "journey_cancelled"
    JOURNEY_PAUSED = "journey_paused"
    JOURNEY_RESUMED = "journey_resumed"


class StepEventType(str, Enum):
    """Step-level lifecycle events with dynamic step name prefix"""

    STEP_STARTED = "started"
    STEP_COMPLETED = "completed"
    STEP_FAILED = "failed"
    STEP_SKIPPED = "skipped"
    STEP_CANCELLED = "cancelled"
    STEP_PAUSED = "paused"
    STEP_RESUMED = "resumed"
    STEP_TIMEDOUT = "timedout"
    STEP_ABORTED = "aborted"
    STEP_INTERRUPTED = "interrupted"


class TaskType(str, Enum):
    """Task types for stream_end event compatibility"""

    JOURNEY = "journey"
    CONVERSATION = "conversation"
    EXECUTION = "execution"


class TaskResponse(str, Enum):
    """Response source for stream_end event compatibility"""

    MCP = "MCP"
    LLM = "LLM"
    EXECUTOR = "EXECUTOR"


class EventBuilder:
    """
    Builder for creating consistent lifecycle events for journey execution

    Features:
    - Journey-level events (created, started, completed, failed)
    - Step-level events with dynamic naming (<stepname>_started, etc.)
    - Integration with MetadataBuilder for consistent metadata
    - Backward compatible with existing stream_end event structure
    - Intelligent event mapping for UI consumption

    Usage:
        # Journey event
        event = EventBuilder.create_journey_event(
            event_type=JourneyEventType.JOURNEY_CREATED,
            tenant_id="tenant-123",
            journey_id="journey-456",
            journey_name="My Journey"
        )

        # Step event with dynamic naming
        event = EventBuilder.create_step_event(
            step_name="data_analysis",
            event_type=StepEventType.STEP_STARTED,
            tenant_id="tenant-123",
            execution_id="exec-789",
            step_id="step-1"
        )
        # Returns: {"type": "data_analysis_started", ...}
    """

    @staticmethod
    def create_journey_event(
        event_type: JourneyEventType,
        tenant_id: str,
        journey_id: str | None = None,
        journey_name: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        session_id: str | None = None,
        total_steps: int | None = None,
        start_time: float | None = None,
        **custom_fields,
    ) -> dict[str, Any]:
        """
        Create a journey-level lifecycle event

        Args:
            event_type: Journey event type
            tenant_id: Tenant identifier
            journey_id: Journey identifier
            journey_name: Journey name
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            session_id: Session ID
            total_steps: Total number of steps in journey
            start_time: Start time for elapsed calculation
            **custom_fields: Additional custom fields

        Returns:
            Journey event dictionary
        """
        elapsed_ms = int((time.time() - start_time) * 1000) if start_time else None

        # Build metadata using MetadataBuilder
        metadata = (
            MetadataBuilder(
                tenant_id=tenant_id,
                transaction_id=transaction_id,
                product_caller=product_caller,
                session_id=session_id,
                **custom_fields,
            )
            .for_execution(execution_id=journey_id)
            .with_fields({"elapsed_ms": elapsed_ms, "timestamp": time.time()})
            .build()
        )

        data: dict[str, Any] = {
            "workflow_id": journey_id,
            "journey_name": journey_name,
            "total_steps": total_steps,
            "metadata": metadata,
        }

        event = {
            "type": "event",
            "eventName": "journey_lifecycle",
            "eventStatus": event_type.value,
            "eventMessage": event_type.value.replace("_", " ").title(),
            "data": {k: v for k, v in data.items() if v is not None},
        }

        return event

    @staticmethod
    def create_step_event(
        step_name: str,
        event_type: StepEventType,
        tenant_id: str,
        execution_id: str | None = None,
        step_id: str | None = None,
        step_number: int | None = None,
        agent_id: str | None = None,
        agent_name: str | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        session_id: str | None = None,
        output: str | None = None,
        error: str | None = None,
        duration_ms: int | None = None,
        start_time: float | None = None,
        **custom_fields,
    ) -> dict[str, Any]:
        """
        Create a step-level lifecycle event with dynamic naming

        Event type format: <step_id>_<event_type>
        Example: "step-1_started", "step-2_completed"

        Args:
            step_name: Step name (will be sanitized and used in event type)
            event_type: Step event type
            tenant_id: Tenant identifier
            execution_id: Execution identifier
            step_id: Step identifier (used for event type naming)
            step_number: Step number
            agent_id: Agent identifier
            agent_name: Agent name
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            session_id: Session ID
            output: Step output (for completed events)
            error: Error message (for failed events)
            duration_ms: Duration in milliseconds
            start_time: Start time for elapsed calculation
            **custom_fields: Additional custom fields

        Returns:
            Step event dictionary
        """
        elapsed_ms = int((time.time() - start_time) * 1000) if start_time else None

        # Build metadata using MetadataBuilder
        metadata = (
            MetadataBuilder(
                tenant_id=tenant_id,
                transaction_id=transaction_id,
                product_caller=product_caller,
                session_id=session_id,
                **custom_fields,
            )
            .for_execution(
                execution_id=execution_id, step_id=step_id, agent_used=agent_id
            )
            .with_fields(
                {
                    "step_name": step_name,
                    "agent_name": agent_name,
                    "elapsed_ms": elapsed_ms,
                    "timestamp": time.time(),
                }
            )
            .build()
        )

        data: dict[str, Any] = {
            "step_id": step_id,
            "step_number": step_number,
            "step_name": step_name,
            "agent_id": agent_id,
            "agent_name": agent_name,
            "output": output,
            "error": error,
            "duration_ms": duration_ms,
            "metadata": metadata,
        }

        event = {
            "type": "event",
            "eventName": "step_lifecycle",
            "eventStatus": event_type.value,
            "eventMessage": f"Step {step_number or step_id or step_name}: {event_type.value}",
            "data": {k: v for k, v in data.items() if v is not None},
        }

        return event

    @staticmethod
    def create_stream_start_event(
        tenant_id: str,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        session_id: str | None = None,
        model: str | None = None,
        chat_id: str | None = None,
        timestamp: float | None = None,
        agentic_mode: bool | None = None,
        agentic_state: str | None = None,
        **custom_fields,
    ) -> dict[str, Any]:
        """
        Create stream_start event with consistent lifecycle structure

        Mirrors create_stream_end_event() for full lifecycle symmetry:
        type='event', eventName='stream_lifecycle', eventStatus='started'

        Args:
            tenant_id: Tenant identifier
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            session_id: Session ID
            model: LLM model name
            chat_id: Chat session identifier
            timestamp: Start timestamp (defaults to time.time())
            agentic_mode: Whether agentic mode is enabled
            agentic_state: Agentic state
            **custom_fields: Additional custom fields

        Returns:
            Stream start event dictionary
        """
        ts = timestamp or time.time()

        metadata = (
            MetadataBuilder(
                tenant_id=tenant_id,
                transaction_id=transaction_id,
                product_caller=product_caller,
                session_id=session_id,
                **custom_fields,
            )
            .with_fields({"timestamp": ts})
            .build()
        )

        event: dict[str, Any] = {
            "type": "event",
            "eventName": "stream_lifecycle",
            "eventStatus": "started",
            "eventMessage": "Stream started",
            "tenant_id": tenant_id,
            "transaction_id": transaction_id,
            "session_id": session_id,
            "model": model,
            "chat_id": chat_id,
            "timestamp": ts,
            "metadata": metadata,
        }

        # Add agentic fields at top level if present
        if agentic_mode is not None:
            event["agentic_mode"] = agentic_mode
        if agentic_state is not None:
            event["agentic_state"] = agentic_state

        # Remove None values
        return {k: v for k, v in event.items() if v is not None}

    @staticmethod
    def create_stream_end_event(
        tenant_id: str,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        session_id: str | None = None,
        is_task_complete: bool = True,
        task_name: TaskType = TaskType.CONVERSATION,
        task_response: TaskResponse = TaskResponse.LLM,
        tool_details: dict[str, Any] | None = None,
        total_chunks: int = 0,
        total_time_ms: int = 0,
        total_characters: int = 0,
        journey_id: str | None = None,
        journey_status: str | None = None,
        steps_completed: int | None = None,
        steps_failed: int | None = None,
        steps_skipped: int | None = None,
        agentic_mode: bool | None = None,
        agentic_state: str | None = None,
        **custom_fields,
    ) -> dict[str, Any]:
        """
        Create stream_end event with journey execution integration

        Backward compatible with existing stream_end structure but enhanced
        with journey execution details

        Args:
            tenant_id: Tenant identifier
            transaction_id: Transaction ID
            product_caller: Product caller identifier
            session_id: Session ID
            is_task_complete: Whether task is complete
            task_name: Task type (journey, conversation, execution)
            task_response: Response source (MCP, LLM, EXECUTOR)
            tool_details: Tool call details (for MCP)
            total_chunks: Total chunks sent
            total_time_ms: Total time in milliseconds
            total_characters: Total characters sent
            journey_id: Journey identifier (for journey tasks)
            journey_status: Journey status (success, failed, partial)
            steps_completed: Number of steps completed
            steps_failed: Number of steps failed
            steps_skipped: Number of steps skipped
            agentic_mode: Whether agentic mode is enabled
            agentic_state: Agentic state (e.g., "complete", "pending")
            **custom_fields: Additional custom fields

        Returns:
            Stream end event dictionary
        """
        # Build metadata using MetadataBuilder - don't include agentic fields here
        metadata = (
            MetadataBuilder(
                tenant_id=tenant_id,
                transaction_id=transaction_id,
                product_caller=product_caller,
                session_id=session_id,
                **custom_fields,
            )
            .with_fields(
                {
                    "timestamp": time.time(),
                    "total_time_ms": total_time_ms,
                    "total_chunks": total_chunks,
                    "total_characters": total_characters,
                }
            )
            .build()
        )

        event = {
            "type": "event",
            "eventName": "stream_lifecycle",
            "eventStatus": "completed" if is_task_complete else "failed",
            "eventMessage": "Stream ended",
            "tenant_id": tenant_id,
            "transaction_id": transaction_id,
            "session_id": session_id,
            "is_task_complete": is_task_complete,
            "task_name": (
                task_name.value if isinstance(task_name, TaskType) else task_name
            ),
            "task_response": (
                task_response.value
                if isinstance(task_response, TaskResponse)
                else task_response
            ),
            "tool_details": tool_details,
            "total_chunks": total_chunks,
            "total_time_ms": total_time_ms,
            "total_characters": total_characters,
            "timestamp": time.time(),
        }

        # Add journey-specific fields if task is journey
        if task_name == TaskType.JOURNEY or task_name == "journey":
            event.update(
                {
                    "journey_id": journey_id,
                    "journey_status": journey_status,
                    "steps_completed": steps_completed,
                    "steps_failed": steps_failed,
                    "steps_skipped": steps_skipped,
                }
            )

        # Add agentic fields at top level if present
        if agentic_mode is not None:
            event["agentic_mode"] = agentic_mode
        if agentic_state is not None:
            event["agentic_state"] = agentic_state

        # Add metadata
        event["metadata"] = metadata

        # Remove None values
        return {k: v for k, v in event.items() if v is not None}

    @staticmethod
    def create_user_scoring_preference_event(
        step_num: str,
        step_payload: dict[str, Any],
        current_weights: dict[str, Any],
        weights_modified: bool = False,
    ) -> dict[str, Any]:
        """
        Create a ``user_preference_scoring`` SSE event.

        Emitted after each step's agent matching when
        ``USER_SCORING_PREFERENCE_ENABLED=true``.  The FE uses it to render
        per-step weight sliders so the user can adjust scoring weights and
        trigger a re-rank.  Agent match details are intentionally excluded —
        this event is purely a trigger for the preference-scoring UI.

        When ``weights_modified=True`` the event indicates that the user has
        changed the scoring weight preferences from the default tenant weights.

        Args:
            step_num:        Step identifier (e.g. "Step: 1").
            step_payload:    Step dict with Phase / Step No. / Step Name / Description.
            current_weights: Active ``ScoringWeights`` dict (tenant or user-supplied).
            weights_modified: True when user has modified weights from tenant defaults.

        Returns:
            SSE event dictionary.
        """
        step_name = step_payload.get('Step Name', f'Step {step_num}')
        event_status = "weights_modified" if weights_modified else "default_weights"
        event_message = (
            f"Step {step_num} re-ranked with custom weights"
            if weights_modified
            else f"Step {step_num} preferences available"
        )
        
        return {
            "type": "event",
            "eventName": "user_preference_scoring",
            "eventStatus": event_status,
            "eventMessage": event_message,
            "data": {
                "step_num": step_num,
                "step_name": step_name,
                "step_payload": step_payload,
                "current_weights": current_weights,
                "weights_modified": weights_modified,
                "timestamp": time.time(),
            }
        }

    @staticmethod
    def format_as_sse(event: dict[str, Any]) -> str:
        """
        Format event as Server-Sent Event

        Args:
            event: Event dictionary

        Returns:
            SSE formatted string
        """
        import json

        return f"data: {json.dumps(event)}\n\n"


class EventMapper:
    """
    Maps internal executor events to UI-expected events
    Provides intelligent event translation and enrichment
    """

    @staticmethod
    def map_executor_status_to_step_event(status: str) -> StepEventType | None:
        """
        Map executor ExecutionStatus to StepEventType

        Args:
            status: ExecutionStatus value (success, failed, pending, etc.)

        Returns:
            Corresponding StepEventType or None
        """
        mapping = {
            "success": StepEventType.STEP_COMPLETED,
            "failed": StepEventType.STEP_FAILED,
            "running": StepEventType.STEP_STARTED,
            "pending": None,  # Don't emit event for pending
            "skipped": StepEventType.STEP_SKIPPED,
            "timeout": StepEventType.STEP_TIMEDOUT,
        }
        return mapping.get(status.lower())

    @staticmethod
    def determine_task_type(
        tool_call_happened: bool, execution_happened: bool
    ) -> TaskType:
        """
        Intelligently determine task type based on execution context

        Args:
            tool_call_happened: Whether MCP tool call occurred
            execution_happened: Whether journey execution occurred

        Returns:
            TaskType enum value
        """
        if execution_happened:
            return TaskType.EXECUTION
        if tool_call_happened:
            return TaskType.JOURNEY
        return TaskType.CONVERSATION

    @staticmethod
    def determine_task_response(
        tool_call_happened: bool, execution_happened: bool
    ) -> TaskResponse:
        """
        Intelligently determine response source

        Args:
            tool_call_happened: Whether MCP tool call occurred
            execution_happened: Whether journey execution occurred

        Returns:
            TaskResponse enum value
        """
        if execution_happened:
            return TaskResponse.EXECUTOR
        if tool_call_happened:
            return TaskResponse.MCP
        return TaskResponse.LLM

    @staticmethod
    def determine_journey_status(
        steps_completed: int, steps_failed: int, total_steps: int
    ) -> str:
        """
        Determine overall journey status

        Args:
            steps_completed: Number of completed steps
            steps_failed: Number of failed steps
            total_steps: Total number of steps

        Returns:
            Status string: "success", "failed", "partial"
        """
        if steps_failed > 0:
            if steps_completed > 0:
                return "partial"  # Some steps completed, some failed
            return "failed"  # All attempted steps failed
        if steps_completed == total_steps:
            return "success"  # All steps completed
        return "partial"  # Not all steps completed


# Convenience functions
def create_journey_event(event_type: JourneyEventType, **kwargs) -> dict[str, Any]:
    """Convenience function for creating journey events"""
    return EventBuilder.create_journey_event(event_type, **kwargs)


def create_step_event(
    step_name: str, event_type: StepEventType, **kwargs
) -> dict[str, Any]:
    """Convenience function for creating step events"""
    return EventBuilder.create_step_event(step_name, event_type, **kwargs)


def create_stream_end_event(**kwargs) -> dict[str, Any]:
    """Convenience function for creating stream_end events"""
    return EventBuilder.create_stream_end_event(**kwargs)
