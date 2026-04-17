"""
Execution Orchestrator
Orchestrates plan execution and real-time SSE event streaming via StreamResponseBuilder.
Bridges the normalized plan executor to SSE streaming.
"""

import asyncio
import base64
import json
import logging
import re

# Import top-level models
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from .event_formatter import format_step_event_as_sse
from .models import ExecutionStatus, HITLToolResponse, StepEvent, StepEventType
from .normalizer import PlanNormalizer
from .presigned_url_fetcher import PresignedURLFetcher
from .step_executor import StepExecutor

# Shared modules (helpers, models) live in reinvention_ai_integration_hub
_ih_dir = str(
    Path(__file__).resolve().parent.parent.parent / "reinvention_ai_integration_hub"
)
if _ih_dir not in sys.path:
    sys.path.insert(0, _ih_dir)

from helpers.event_builder import (
    EventBuilder,
    StepEventType as BuilderStepEventType,
)
from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class ExecutionOrchestrator:
    """
    Orchestrator for plan execution with real-time SSE event streaming.
    Bridges the normalized plan executor to StreamResponseBuilder for SSE output.

    Agent configuration is now embedded in normalized plans via agent_metadata,
    eliminating runtime database lookups during execution.

    Responsibilities:
    - Normalize agent-matching payloads into executable plans
    - Execute plans step-by-step via StepExecutor
    - Stream step events as SSE in real-time
    - Format events with proper lifecycle naming
    """

    def __init__(
        self,
        tenant_config: TenantConfig,
        tenant_id: str,
    ):
        """
        Initialize the execution orchestrator.

        Args:
            tenant_config: Tenant configuration
            tenant_id: Tenant ID
        """
        self.tenant_config = tenant_config
        self.tenant_id = tenant_id
        self.normalizer = PlanNormalizer()
        self.executor = StepExecutor(tenant_config)

    async def submit_hitl_response(
        self,
        execution_id: str,
        response: HITLToolResponse,
    ) -> bool:
        """
        Submit a human response for an in-flight HITL pause.

        If the response is a missing_input with a presigned URL value for a
        file parameter, the URL is fetched, converted to base64, and the
        value is replaced before queuing.

        The response is placed into the per-execution HITL queue consumed
        by the paused activity.  Returns True if a queue was found and the
        response placed, False when the execution_id is not (or no longer)
        active.
        """
        # Fetch presigned URLs in provided_inputs and convert to base64
        if response.scenario == "missing_input" and response.provided_inputs:
            for key, value in response.provided_inputs.items():
                if isinstance(value, str) and value.startswith(("http://", "https://")):
                    logger.info(
                        f"[HITL] Detected presigned URL in provided_inputs['{key}'], fetching..."
                    )
                    fetcher = PresignedURLFetcher(timeout=30)
                    fetch_result = await fetcher.fetch(value)
                    if fetch_result:
                        content_bytes, content_type, filename = fetch_result
                        b64_content = base64.b64encode(content_bytes).decode("utf-8")
                        response.provided_inputs[key] = b64_content
                        logger.info(
                            f"[HITL] Fetched and base64-encoded presigned URL for '{key}': "
                            f"{len(content_bytes)} bytes, type={content_type}, "
                            f"filename={filename}"
                        )
                    else:
                        logger.warning(
                            f"[HITL] Failed to fetch presigned URL for '{key}', "
                            "passing raw URL value to tool"
                        )

        queue = self.executor.get_hitl_queue(execution_id)
        if queue is None:
            logger.warning(
                f"[HITL] submit_hitl_response: no active HITL queue for execution {execution_id}"
            )
            return False
        # put_nowait is safe because we never overflow: one HITL pause at a time
        queue.put_nowait(response)
        logger.info(
            f"[HITL] Queued HITL response for execution {execution_id}: "
            f"scenario={response.scenario}, decision={response.decision}"
        )
        return True

    async def execute_and_stream(
        self,
        matching_payload: dict[str, Any],
        execution_id: str | None = None,
        step_selection: (
            dict[str, Any] | None
        ) = None,  # reserved for future local-executor filtering
        presigned_url: str | None = None,
    ) -> AsyncIterator[str]:
        """
        Execute a plan and stream events as SSE in real-time.

        Args:
            matching_payload: Agent matching result payload
            execution_id: Optional execution ID
            step_selection: Optional step selection for filtering
            presigned_url: Optional presigned URL to fetch context data from

        Yields:
            SSE-formatted event strings
        """
        try:
            # Normalize the plan
            logger.info("Normalizing agent-matching payload into execution plan")

            # TODO - Market Research UMP - Demo (Not product due to scripted flow)
            # Debug log to trace toolMetadata in matching_payload before normalization
            for m in matching_payload.get("matches", []):
                if m.get("toolMetadata"):
                    logger.info(
                        f"[EXEC-DEBUG] Step {m.get('stepNumber')} has toolMetadata: "
                        f"{m['toolMetadata'].get('tool_name')}"
                    )

            plan = self.normalizer.normalize(matching_payload)

            logger.info(f"Normalized plan: {len(plan.steps)} steps")

            # Fetch presigned data once before execution (if URL provided)
            presigned_data = None
            if presigned_url:
                logger.info(
                    f"Fetching presigned data from URL: {presigned_url[:100]}..."
                )
                fetcher = PresignedURLFetcher(timeout=300)
                fetch_result = await fetcher.fetch(presigned_url)
                if fetch_result:
                    content_bytes, content_type, filename = fetch_result
                    presigned_data = {
                        "content": content_bytes,
                        "content_type": content_type,
                        "filename": filename,
                    }
                    logger.info(
                        f"Successfully fetched {len(content_bytes)} bytes from presigned URL "
                        f"(type: {content_type}, filename: {filename})"
                    )
                else:
                    logger.warning(
                        "Failed to fetch presigned data, continuing without it"
                    )

            # Create async queue for real-time event streaming
            event_queue: asyncio.Queue = asyncio.Queue()

            # Sentinel value to signal completion
            DONE = object()

            # Ensure execution_id is set before registering the HITL queue
            import uuid as _uuid

            if not execution_id:
                execution_id = f"exec-{_uuid.uuid4().hex[:12]}"

            # Create a HITL response queue and register it for this execution
            hitl_response_queue: asyncio.Queue = asyncio.Queue()
            self.executor.register_hitl_queue(execution_id, hitl_response_queue)

            async def on_step_event(event: StepEvent):
                """Put events into queue as they occur"""
                await event_queue.put(event)

            # Execute the plan in background task
            async def run_executor():
                try:
                    logger.info(f"Starting plan execution for {len(plan.steps)} steps")
                    if presigned_data:
                        logger.info(
                            f"Passing presigned data to executor: "
                            f"filename={presigned_data.get('filename')}, "
                            f"type={presigned_data.get('content_type')}, "
                            f"size={len(presigned_data.get('content', b''))} bytes"
                        )
                    result = await self.executor.execute(
                        plan=plan,
                        tenant_id=self.tenant_id,
                        on_step_event=on_step_event,
                        execution_id=execution_id,
                        presigned_data=presigned_data,
                    )
                    logger.info(
                        f"Execution completed with status: {result.status}, "
                        f"completed: {result.steps_completed}/{len(plan.steps)}"
                    )
                    # Signal completion
                    await event_queue.put(DONE)
                    return result
                except Exception as e:
                    logger.error(f"Executor task failed: {e}", exc_info=True)
                    # Put error and sentinel
                    await event_queue.put(e)
                    await event_queue.put(DONE)
                    raise
                finally:
                    # Always clean up the HITL queue when execution ends
                    self.executor.unregister_hitl_queue(execution_id)

            # Start execution in background
            executor_task = asyncio.create_task(run_executor())

            # Stream events as they arrive in real-time
            while True:
                event = await event_queue.get()

                # Check for completion sentinel
                if event is DONE:
                    break

                # Check for exception
                if isinstance(event, Exception):
                    error_event = {
                        "type": "execution_error",
                        "error": str(event),
                        "message": f"Execution failed: {event!s}",
                    }
                    yield f"data: {json.dumps(error_event)}\n\n"
                    break

                # Yield event immediately as SSE
                yield self._format_event_as_sse(event)

            # Wait for executor to finish (should already be done)
            await executor_task

        except Exception as e:
            logger.error(f"Execution stream failed: {e}", exc_info=True)
            # Emit error event
            error_event = {
                "type": "execution_error",
                "error": str(e),
                "message": f"Execution failed: {e!s}",
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    def _format_event_as_sse(self, event: StepEvent) -> str:
        """
        Format a StepEvent as an SSE event string.
        Delegates to the shared event_formatter so both local and Temporal
        backends produce identical SSE wire format.

        Args:
            event: StepEvent Pydantic object

        Returns:
            SSE-formatted event string
        """
        return format_step_event_as_sse(event, self.tenant_id)

    def _format_event_as_sse_UNUSED(
        self, event: StepEvent
    ) -> str:  # kept for reference
        """Legacy inline formatter — superseded by event_formatter.py."""
        # Get event type
        event_type = (
            event.type.value if isinstance(event.type, StepEventType) else event.type
        )

        # Handle journey-level events
        if event_type == "execution_start":
            # This is journey_run_started (already emitted by StepExecutor)
            event_data = {
                "type": "journey_run_started",
                "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                "message": event.message,
            }
            return f"data: {json.dumps(event_data)}\n\n"

        if event_type in ("execution_complete", "execution_failed"):
            # This is journey_run_completed
            event_data = {
                "type": "journey_run_completed",
                "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                "message": event.message,
                "status": (
                    "completed" if event_type == "execution_complete" else "failed"
                ),
            }
            # Include step counts from execution_summary (set by StepExecutor on completion events)
            if event.execution_summary:
                event_data["steps_completed"] = event.execution_summary.get(
                    "steps_completed", 0
                )
                event_data["steps_failed"] = event.execution_summary.get(
                    "steps_failed", 0
                )
                event_data["steps_skipped"] = event.execution_summary.get(
                    "steps_skipped", 0
                )
                event_data["total_steps"] = event.execution_summary.get(
                    "total_steps", 0
                )
            return f"data: {json.dumps(event_data)}\n\n"

        # Handle step-level events with dynamic naming
        if event.step:
            step_name = event.step.name

            # Map executor event types to StepEventType
            step_event_type_mapping = {
                "step_started": BuilderStepEventType.STEP_STARTED,
                "step_completed": BuilderStepEventType.STEP_COMPLETED,
                "step_failed": BuilderStepEventType.STEP_FAILED,
                "step_skipped": BuilderStepEventType.STEP_SKIPPED,
            }

            builder_event_type = step_event_type_mapping.get(event_type)

            if builder_event_type:
                # Extract step number (handle both "Step: 1" format and integer)
                step_num = None
                if event.step.step_number:
                    if isinstance(event.step.step_number, int):
                        step_num = event.step.step_number
                    elif isinstance(event.step.step_number, str):
                        if ":" in event.step.step_number:
                            try:
                                step_num = int(
                                    event.step.step_number.split(":")[-1].strip()
                                )
                            except (ValueError, IndexError):
                                pass
                        else:
                            try:
                                step_num = int(event.step.step_number)
                            except ValueError:
                                pass

                # Create proper lifecycle event using EventBuilder
                lifecycle_event = EventBuilder.create_step_event(
                    step_name=step_name,
                    event_type=builder_event_type,
                    tenant_id=self.tenant_id,
                    step_id=event.step.step_id,
                    step_number=step_num,
                    agent_id=event.step.matched_agent_id,
                    agent_name=event.step.matched_agent_name,
                    output=event.result.output if event.result else None,
                    error=event.result.error if event.result else None,
                    duration_ms=event.result.duration_ms if event.result else None,
                )

                # Add step info for backward compatibility
                lifecycle_event["step"] = {
                    "step_id": event.step.step_id,
                    "step_number": event.step.step_number,
                    "name": event.step.name,
                    "matched_agent_id": event.step.matched_agent_id,
                    "matched_agent_name": event.step.matched_agent_name,
                }

                # Add result info if available
                if event.result:
                    lifecycle_event["result"] = {
                        "step_id": event.result.step_id,
                        "status": (
                            event.result.status.value
                            if isinstance(event.result.status, ExecutionStatus)
                            else event.result.status
                        ),
                        "output": event.result.output,
                        "error": event.result.error,
                        "duration_ms": event.result.duration_ms,
                        "agent_used": event.result.agent_used,
                        "metadata": event.result.metadata,
                    }
                    # Add step_output for frontend display
                    if event.result.output:
                        lifecycle_event["step_output"] = event.result.output
                        logger.info(
                            f"SSE Event: {event_type} - step_output length: {len(event.result.output)}"
                        )

                # Log the actual SSE event for debugging
                event_type_sent = lifecycle_event.get("type", "unknown")
                has_output = (
                    "output" in lifecycle_event or "step_output" in lifecycle_event
                )
                output_field = lifecycle_event.get("output", "")
                step_output_field = lifecycle_event.get("step_output", "")
                output_len = (
                    len(output_field) if output_field else len(step_output_field)
                )
                logger.info(
                    f"Sending SSE: type='{event_type_sent}', has_output={has_output}, output_length={output_len}"
                )
                logger.info(
                    f"  output field present: {'output' in lifecycle_event}, step_output present: {'step_output' in lifecycle_event}"
                )
                if output_field:
                    logger.info(f"  output preview: {output_field[:100]}...")

                return EventBuilder.format_as_sse(lifecycle_event)

        # Fallback for other event types (backward compatibility)
        event_data = {
            "type": event_type,
            "timestamp": event.timestamp.isoformat() if event.timestamp else None,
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
            event_data["result"] = {
                "step_id": event.result.step_id,
                "status": (
                    event.result.status.value
                    if isinstance(event.result.status, ExecutionStatus)
                    else event.result.status
                ),
                "output": event.result.output,
                "error": event.result.error,
                "duration_ms": event.result.duration_ms,
                "agent_used": event.result.agent_used,
                "metadata": event.result.metadata,
            }
            if event.result.output:
                event_data["step_output"] = event.result.output

        return f"data: {json.dumps(event_data)}\n\n"

    @staticmethod
    def extract_matching_payload(messages: list[Any]) -> dict[str, Any] | None:
        """
        Extract agent-matching payload from conversation messages.

        Looks for assistant messages containing matching payload JSON.

        Args:
            messages: List of ChatMessage objects

        Returns:
            Matching payload dict if found, None otherwise
        """
        # Search backwards through messages for assistant messages with matching data
        for msg in reversed(messages):
            if msg.role != "assistant":
                continue

            content = msg.content or ""

            # Look for JSON blocks or structured data
            # Try to find matching payload markers
            if '"matches"' in content and '"strategy"' in content:
                try:
                    # Try to extract JSON
                    # Look for JSON object starting with {
                    start_idx = content.find("{")
                    if start_idx == -1:
                        continue

                    # Find matching closing brace
                    # Simple approach: try to parse from this point
                    for end_idx in range(len(content), start_idx, -1):
                        try:
                            json_str = content[start_idx:end_idx]
                            payload = json.loads(json_str)

                            # Validate it looks like a matching payload
                            if "matches" in payload:
                                logger.info(
                                    "Found matching payload in assistant message"
                                )
                                return payload
                        except json.JSONDecodeError:
                            continue

                except Exception as e:
                    logger.warning(f"Failed to extract matching payload: {e}")
                    continue

        return None
