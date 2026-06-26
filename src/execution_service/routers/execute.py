"""
Execute router — POST /v1/journeys/{journey_id}/execute/stream

Starts execution of a journey and returns an SSE event stream.
Supports full journey, phase-filtered, or step-filtered execution.
"""

import asyncio
import json
import logging
import re
from typing import Any

from auth import TokenClaims, get_token_claims
from fastapi import APIRouter, Body, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse

from execution_service.models.requests import ExecuteJourneyRequest
from execution_service.routers.journeys import _get_journey_store
from execution_service.core.temporal_client import ExecutionServiceTemporalClient
from execution_service.utils.validation import validate_product_caller, validate_trace_id, validate_transaction_id
from execution_service.executor.models import StepEvent
from execution_service.executor.event_formatter import format_step_event_as_sse
from utils.control_team_event_emitter import (
    emit_control_team_event,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/journeys", tags=["execute"])

# Module-level singleton — set by app.py
_execution_client: ExecutionServiceTemporalClient | None = None


def set_execution_client(client: ExecutionServiceTemporalClient) -> None:
    global _execution_client
    _execution_client = client


def _get_execution_client() -> ExecutionServiceTemporalClient:
    if _execution_client is None:
        raise HTTPException(
            status_code=503,
            detail="Temporal executor is not available.",
        )
    return _execution_client


# ── Generic ticket/reference ID extraction ────────────────────────────────────
# Matches common ITSM, JIRA, Salesforce, and generic reference patterns.
_TICKET_ID_PATTERNS = [
    re.compile(r"\b(INC\d{5,})\b", re.IGNORECASE),  # ServiceNow: INC0010001
    re.compile(r"\b(CHG\d{5,})\b", re.IGNORECASE),  # ServiceNow change
    re.compile(r"\b(PRB\d{5,})\b", re.IGNORECASE),  # ServiceNow problem
    re.compile(r"\b(RITM\d{5,})\b", re.IGNORECASE),  # ServiceNow request item
    re.compile(r"\b([A-Z]{2,10}-\d{1,8})\b"),  # JIRA: PROJ-123
    re.compile(r"\b(CASE\d{5,})\b", re.IGNORECASE),  # Salesforce case
    re.compile(r"\b(CS-?\d{5,})\b", re.IGNORECASE),  # Salesforce alt
    re.compile(r"\b(#\d{4,})\b"),  # Generic: #12345
]

# Exclude example/placeholder patterns
_PLACEHOLDER_HINTS = ("e.g.", "example", "for instance", "such as", "like ", "e.g ")

# Match a single `key=value` pair on a Context: line.  The value is bounded
# to ID-safe characters so it stops at the first `.`, `;`, `|`, or whitespace —
# this prevents capturing trailing punctuation (e.g. `INC0010001;`) or
# downstream fields (e.g. ` Repository: ...`) from the new multi-sentence
# Context format `Context: incident=INC0010001. Repository: <url> | Branch: <b>.`
_CONTEXT_LINE_RE = re.compile(r"Context:\s*(\w+)\s*=\s*([^\s.;|,]+)", re.MULTILINE)


def _extract_ticket_ids_from_text(text: str) -> dict[str, str]:
    """
    Extract ticket/reference IDs from free text.

    Returns a dict of {id_type: id_value}, e.g. {"incident": "INC0010001"}.
    Skips example/placeholder mentions.
    """
    if not text:
        return {}

    results: dict[str, str] = {}

    # First try structured Context: lines (highest priority)
    for m in _CONTEXT_LINE_RE.finditer(text):
        key = m.group(1).strip().lower()
        value = m.group(2).strip()
        if value and not any(
            h in text[max(0, m.start() - 40) : m.start()].lower()
            for h in _PLACEHOLDER_HINTS
        ):
            results[key] = value

    if results:
        return results

    # Fall back to regex patterns
    type_map = {
        0: "incident",
        1: "change",
        2: "problem",
        3: "request_item",
        4: "ticket",
        5: "case",
        6: "case",
        7: "ticket",
    }
    for idx, pattern in enumerate(_TICKET_ID_PATTERNS):
        for m in pattern.finditer(text):
            prefix = text[max(0, m.start() - 40) : m.start()].lower()
            if any(h in prefix for h in _PLACEHOLDER_HINTS):
                continue
            id_type = type_map.get(idx, "ticket")
            results[id_type] = m.group(1)
            return results  # Return first match to avoid noise

    return results


def _inject_user_context_into_steps(
    plan_dict: dict[str, Any],
    state: dict[str, Any],
) -> None:
    """
    Extract user-provided identifiers from journey state and inject
    them into step descriptions as `Context:` lines.

    This ensures agents can always recover user-supplied IDs (ticket
    numbers, case IDs, etc.) regardless of whether the planning LLM
    followed the context injection rule.
    """
    # Sources to scan for ticket IDs (in priority order)
    sources: list[str] = []
    if state.get("clarification_answers"):
        sources.append(str(state["clarification_answers"]))
    if state.get("plan"):
        # The plan markdown usually mentions the ticket in its narrative
        plan_text = (
            state["plan"]
            if isinstance(state["plan"], str)
            else json.dumps(state["plan"])
        )
        sources.append(plan_text[:3000])  # First 3k chars is enough

    extracted: dict[str, str] = {}
    for src in sources:
        extracted = _extract_ticket_ids_from_text(src)
        if extracted:
            break

    if not extracted:
        return

    # Build context suffix
    context_parts = [f"{k}={v}" for k, v in extracted.items()]
    context_line = f" Context: {', '.join(context_parts)}."

    # Inject into steps that don't already have a Context: line
    steps = plan_dict.get("steps", [])
    for step in steps:
        desc = step.get("description") or ""
        if "Context:" not in desc:
            step["description"] = (
                (desc.rstrip() + context_line) if desc else context_line.strip()
            )

    if extracted:
        logger.info(
            "[EXECUTE] Injected user context into %d step descriptions: %s",
            len(steps),
            extracted,
        )


@router.post("/{journey_id}/execute/stream")
async def execute_journey_stream(
    journey_id: str,
    request: ExecuteJourneyRequest | None = Body(None),
    token_claims: TokenClaims = Depends(get_token_claims),
    tenant_id: str = Header(..., alias="tenant-id"),
    trace_id: str | None = Header(None, alias="trace-id", description="Trace ID for distributed tracing"),
    x_transaction_id: str | None = Header(None, alias="x-transactionId", description="Transaction ID"),
    x_product_caller: str | None = Header(None, alias="x-productCaller", description="Product caller identifier"),
):
    """
    Execute a journey with real-time SSE event streaming.

    Supports:
    - Full execution (empty body)
    - Phase-filtered (phase_ids)
    - Step-filtered (step_ids)
    """
    trace_id = validate_trace_id(trace_id)
    x_transaction_id = validate_transaction_id(x_transaction_id)
    x_product_caller = validate_product_caller(x_product_caller)

    logger.info(
        "Execute journey stream - api=POST /v1/journeys/{journey_id}/execute/stream, journey: %s, tenant: %s, trace_id: %s, x_transaction_id: %s, x_product_caller: %s",
        journey_id, tenant_id, trace_id, x_transaction_id, x_product_caller,
    )
    store = _get_journey_store()
    client = _get_execution_client()

    # Verify journey state allows execution
    state: dict[str, Any] = {}
    try:
        state = await store.get_journey_state(tenant_id, journey_id)
        current_status = state.get("status", "")
        if current_status == "COMPLETE":
            # Rerun: transition COMPLETE → APPROVED, clear results based on scope
            rerun_step_ids = request.step_ids if request else None
            rerun_phase_ids = request.phase_ids if request else None
            await store.rerun_journey(
                tenant_id=tenant_id,
                journey_id=journey_id,
                step_ids=rerun_step_ids,
                phase_ids=rerun_phase_ids,
            )
        elif current_status == "running":
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is already running.",
            )
        elif current_status not in ("APPROVED",):
            raise HTTPException(
                status_code=409,
                detail=f"Journey {journey_id} is in '{current_status}' state. "
                "Plan must be approved before execution.",
            )
    except HTTPException:
        raise
    except Exception:
        pass  # If state query fails, let it proceed and fail naturally

    # Fetch stored payload
    try:
        payload_data = await store.get_journey_payload(
            tenant_id=tenant_id,
            journey_id=journey_id,
        )
    except Exception:
        raise HTTPException(status_code=404, detail=f"Journey not found: {journey_id}")

    payload = payload_data.get("payload", {})
    if not payload:
        raise HTTPException(
            status_code=409,
            detail=f"Journey {journey_id} has no stored payload.",
        )

    # Build step selection from request
    step_selection: dict[str, Any] | None = None
    presigned_urls: list[str] | None = None
    if request:
        if request.phase_ids or request.step_ids:
            step_selection = {
                "phases": request.phase_ids or [],
                "step_ids": request.step_ids or [],
            }
        presigned_urls = request.presigned_urls

    # Normalize stored payload — PlanNormalizer handles both phases and matches formats
    from execution_service.executor.normalizer import PlanNormalizer

    normalizer = PlanNormalizer()
    plan = normalizer.normalize(payload)
    plan_dict = plan.model_dump()

    if request and request.conversation_summary:
        metadata = plan_dict.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
            plan_dict["metadata"] = metadata
        metadata["conversation_summary"] = request.conversation_summary
        logger.warning(
            "[EXECUTE][CONV-SUMMARY] Added conversation summary to execution metadata (len=%d)",
            len(request.conversation_summary),
        )

    # ── Inject user-provided identifiers into step descriptions ──────────
    # The planning LLM is instructed to append `Context: incident=XXXX.` to
    # step descriptions, but it doesn't always follow the rule.  As a safety
    # net, extract ticket/reference IDs from the journey state (plan markdown,
    # clarification answers) and inject them into steps that lack a Context line.
    # This is generic: supports INC (ServiceNow), PROJ-123 (JIRA), CASE/CS
    # (Salesforce), and arbitrary identifiers from the Context: line.
    _inject_user_context_into_steps(plan_dict, state if isinstance(state, dict) else {})

    # Start execution workflow
    exec_workflow_id, exec_run_id = await client.start_execution(
        tenant_id=tenant_id,
        journey_id=journey_id,
        plan_dict=plan_dict,
        step_selection=step_selection,
        presigned_urls=presigned_urls,
        caller_token=token_claims.token_str,
    )

    # Stream events via SSE polling with proper formatting
    async def event_stream():
        """Poll execution workflow for events, format as canonical SSE, and emit."""
        try:
            # Emit a synthetic lifecycle event up-front so clients can correlate
            # the execution workflow ID back to the journey_id (needed for HITL
            # signals routed via /v1/journeys/{journey_id}/input).
            bootstrap_event = {
                "type": "event",
                "eventName": "journey_lifecycle",
                "eventStatus": "journey_run_started",
                "eventMessage": "Journey Run Started",
                "data": {
                    "journey_id": journey_id,
                    "workflow_id": exec_workflow_id,
                    "tenant_id": tenant_id,
                },
            }
            yield f"data: {json.dumps(bootstrap_event)}\n\n"

            seen_events = 0
            terminal_states = {"success", "failed", "cancelled"}

            while True:
                await asyncio.sleep(2)

                events = await client.query_execution_events(
                    exec_workflow_id, run_id=exec_run_id
                )
                new_events = events[seen_events:]
                if new_events:
                    for event in new_events:
                        sse_str = _format_event(event, tenant_id)
                        # Log every event emission so we can confirm IH is sending
                        event_name = event.get("type", "unknown")
                        event_status = event.get("eventStatus") or event.get("status", "")
                        step_obj = event.get("step") or {}
                        step_id = step_obj.get("step_id") or step_obj.get("step_number") or event.get("step_id", "")
                        logger.info(
                            "[POST][SSE-EMIT] journey=%s step=%s | event=%s status=%s | seq=%d",
                            journey_id, step_id, event_name, event_status, seen_events + 1,
                        )
                        yield sse_str
                    seen_events = len(events)
                else:
                    # SSE comment — invisible to browsers/Canvas, but sends bytes
                    # through nginx so the proxy never treats this as an idle
                    # connection and resets it mid-journey.
                    yield ": keepalive\n\n"

                status = await client.query_execution_status(
                    exec_workflow_id, run_id=exec_run_id
                )
                current_status = status.get("status", "running")
                logger.debug(
                    "[POST][SSE-POLL] journey=%s | wf_status=%s events_seen=%d",
                    journey_id, current_status, seen_events,
                )

                if current_status in terminal_states:
                    logger.info(
                        "[POST][SSE-TERMINAL] journey=%s | status=%s | completed=%s failed=%s skipped=%s | closing stream",
                        journey_id, current_status,
                        status.get("steps_completed"), status.get("steps_failed"), status.get("steps_skipped"),
                    )
                    # Final poll to catch any remaining events
                    final_events = await client.query_execution_events(
                        exec_workflow_id, run_id=exec_run_id
                    )
                    for event in final_events[seen_events:]:
                        sse_str = _format_event(event, tenant_id)
                        yield sse_str

                    # Sync final execution counters to store workflow cumulatively.
                    # Read existing store counts first so partial executions accumulate
                    # rather than overwrite (e.g. two 1-step runs → total 2 completed).
                    try:
                        existing_state = await store.get_journey_state(
                            tenant_id=tenant_id, journey_id=journey_id
                        )
                    except Exception:
                        existing_state = {}

                    exec_completed = status.get("steps_completed", 0)
                    exec_failed = status.get("steps_failed", 0)
                    exec_skipped = status.get("steps_skipped", 0)
                    cumulative_completed = (
                        existing_state.get("steps_completed", 0) + exec_completed
                    )
                    cumulative_failed = (
                        existing_state.get("steps_failed", 0) + exec_failed
                    )
                    cumulative_skipped = (
                        existing_state.get("steps_skipped", 0) + exec_skipped
                    )
                    plan_total_steps = len(plan_dict.get("steps", []))

                    try:
                        await client.sync_execution_state(
                            tenant_id=tenant_id,
                            journey_id=journey_id,
                            state={
                                "current_step": status.get("current_step"),
                                "steps_completed": cumulative_completed,
                                "steps_failed": cumulative_failed,
                                "steps_skipped": cumulative_skipped,
                                "total_steps": plan_total_steps,
                            },
                        )
                        logger.info(
                            f"Synced execution state to store for {journey_id}: "
                            f"cumulative completed={cumulative_completed}/{plan_total_steps}"
                        )
                    except Exception as e:
                        logger.warning(
                            f"Failed to sync execution state for {journey_id}: {e}"
                        )

                    # Sync step results from execution workflow to store workflow
                    try:
                        step_results = await client.query_execution_step_results(
                            exec_workflow_id, run_id=exec_run_id
                        )
                        if step_results:
                            await client.sync_step_results(
                                tenant_id=tenant_id,
                                journey_id=journey_id,
                                step_results=step_results,
                            )
                            logger.info(
                                f"Synced {len(step_results)} step results to store for {journey_id}"
                            )
                    except Exception as e:
                        logger.warning(
                            f"Failed to sync step results for {journey_id}: {e}"
                        )

                    # Determine if ALL plan steps are now complete across all runs.
                    # Use cumulative count — works for both single full runs and
                    # multiple partial runs that together cover all steps.
                    all_steps_succeeded = (
                        current_status == "success"
                        and cumulative_completed == plan_total_steps
                        and plan_total_steps > 0
                        and cumulative_failed == 0
                    )

                    # Transition store workflow based on outcome
                    try:
                        if all_steps_succeeded:
                            # Full journey executed successfully — mark as COMPLETE (terminal)
                            await client.complete_planning(
                                tenant_id=tenant_id,
                                journey_id=journey_id,
                            )
                            logger.info(
                                f"Journey {journey_id} fully completed "
                                f"({cumulative_completed}/{plan_total_steps} steps)"
                            )
                        else:
                            # Partial execution, failed, or cancelled — revert to APPROVED
                            # so the journey can be re-executed or updated.
                            await client.revert_to_approved(
                                tenant_id=tenant_id,
                                journey_id=journey_id,
                            )
                            logger.info(
                                f"Journey {journey_id} reverted to APPROVED "
                                f"(status={current_status}, "
                                f"cumulative_completed={cumulative_completed}/{plan_total_steps})"
                            )
                    except Exception as e:
                        logger.warning(f"Failed to finalize journey {journey_id}: {e}")
                    break
        except asyncio.CancelledError:
            # Client disconnected (nginx dropped the connection, browser tab closed, etc.)
            logger.warning(
                "[POST][SSE-CANCELLED] journey=%s | stream cancelled by client/proxy | events_seen=%d",
                journey_id, seen_events,
            )
            raise  # Must re-raise so asyncio can clean up the task
        except Exception as poll_err:
            logger.error(
                "[POST][SSE-ERROR] journey=%s exec_wf=%s | error=%s",
                journey_id,
                exec_workflow_id,
                poll_err,
                exc_info=True,
            )
            error_event = {
                "type": "error",
                "error": "Execution stream encountered an internal error.",
                "journey_id": journey_id,
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "X-Accel-Buffering": "no",  # Tells nginx to flush SSE bytes immediately
        },
    )


def _format_event(event: dict[str, Any], tenant_id: str) -> str:
    """
    Format a workflow event dict as a canonical SSE event string.

    Reconstructs a StepEvent from the serialized dict and passes it through
    the shared event_formatter for byte-identical output to the local executor.
    Falls back to raw JSON for events that cannot be deserialized.
    """
    try:
        step_event = StepEvent.model_validate(event)
        return format_step_event_as_sse(step_event, tenant_id)
    except Exception:
        safe = {k: v for k, v in event.items() if k != "event_index"}
        return f"data: {json.dumps(safe)}\n\n"
