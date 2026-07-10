"""
Planning Stream Handler

Drives the shared LLM streaming core for the M1 planning path.

Owns:
- MCPConnector setup (MCP tools on/off decision)
- StreamResponseBuilder loop + thinking summarizer
- Post-stream DRAFT / FINAL / THINKING state detection
- Agent matching and payload embedding
- Evaluation trigger
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from core.mcp_connector import MCPConnector
from core.planning_orchestrator import AgentActivityEmitter
from helpers.stream_response_builder import StreamResponseBuilder, stream_summarize_thinking
from models.evaluation import EvaluationPhase
from models.planning import WorkflowState, WorkflowType
from services.evaluation_service import get_evaluation_service

if TYPE_CHECKING:
    from models.context_builder import ContextBuildResult
    from models.chat_completion import ChatCompletionRequest
    from models.tenant_config import TenantConfig
    from services.planning_service import PlanningService
    from services.workflow_plan_parser import WorkflowPlanParser
    from services.form_metadata_extractor import FormMetadataExtractor
    from helpers.request_activity_log import RequestActivityLog

logger = logging.getLogger(__name__)


@dataclass
class PlanningStreamResult:
    """Carries evaluation state back to the JBS coordinator after streaming completes."""

    eval_pending: bool = False
    eval_phase: EvaluationPhase | None = None
    eval_with_context: str | None = None


def _build_agent_assignment_hint(payload: dict) -> str:
    """Build a human-readable agent-assignment line for the thinking panel.

    Groups matches by primary agent name and lists the step names each agent
    is handling.  Returns an empty string when there are no matches.
    """
    matches = payload.get("matches", [])
    if not matches:
        return ""

    agent_steps: dict[str, list[str]] = {}
    for m in matches:
        agent_name = (m.get("primaryAgent") or {}).get("agentName") or "Assigned Agent"
        step_name = m.get("stepName") or m.get("step_name") or ""
        agent_steps.setdefault(agent_name, []).append(step_name)

    parts = []
    for agent_name, steps in list(agent_steps.items())[:5]:
        step_list = ", ".join(s for s in steps[:3] if s)
        suffix = "..." if len(steps) > 3 else ""
        parts.append(f"{agent_name} handling {step_list}{suffix}")

    if not parts:
        return ""
    return "Assigning specialist agents — " + "; ".join(parts) + "..."


def _sa_slug_to_title(slug: str) -> str:
    """Convert a Standard Approach slug to a human-readable title."""
    return " ".join(word.capitalize() for word in slug.replace("-", " ").split())


class PlanningStreamHandler:
    """Shared LLM streaming core for the M1 planning path.

    Construct once per JourneyBuilderService instance and call ``stream()``
    per planning turn.  After the async-for loop completes, read evaluation
    state via ``get_last_result()``.
    """

    def __init__(
        self,
        plan_parser: WorkflowPlanParser,
        form_extractor: FormMetadataExtractor,
    ) -> None:
        self._plan_parser = plan_parser
        self._form_extractor = form_extractor
        self._result = PlanningStreamResult()

    def get_last_result(self) -> PlanningStreamResult:
        """Return evaluation state from the most recent ``stream()`` call."""
        return self._result

    async def stream(
        self,
        *,
        request: ChatCompletionRequest,
        wf,
        tenant_config: TenantConfig,
        tenant_id: str,
        transaction_id: str | None,
        product_caller: str | None,
        replan_mode: bool,
        context_result: ContextBuildResult | None,
        activity_log: RequestActivityLog,
        emitter: AgentActivityEmitter,
        planning_svc: PlanningService,
        raw_eval_messages: list,
        eval_model: str,
    ) -> AsyncIterator[str]:
        """Stream the LLM planning response and run post-stream state detection.

        Yields SSE chunks.  After the loop completes, ``get_last_result()``
        returns evaluation metadata for the coordinator to act on.
        """
        # Reset result for this call
        self._result = PlanningStreamResult()

        # ── MCP tools decision ────────────────────────────────────────────────
        # Disable MCP tools when Method1 returns a pre-synthesised sa_plan:
        # the LLM must not override the indicative journey with tool calls.
        # Also disabled in replan mode (inline edits need no tools).
        _skip_mcp = (
            context_result is not None
            and context_result.method_one_retrieval
            and context_result.has_sa_plan
        )
        _connector = MCPConnector(
            tenant_config=tenant_config,
            transaction_id=transaction_id,
            product_caller=product_caller,
            include_mcp_tools=not replan_mode and not _skip_mcp,
        )
        if replan_mode:
            logger.info(
                "[PLANNING] Re-planning mode: MCP tools disabled for streaming LLM call"
            )
        if _skip_mcp:
            logger.info(
                "[PLANNING] Method1 sa_plan present: MCP tools disabled to preserve indicative journey"
            )

        _response_builder = StreamResponseBuilder(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            model=request.model,
            chat_id=request.chat_id,
            enable_journey_context_tracking=True,
            conversation_messages=request.messages,
        )

        # Yield stream start
        yield _response_builder.build_stream_start_event()

        # ── LLM streaming loop ────────────────────────────────────────────────
        _raw_stream = _connector.chat_completion_stream(request)
        try:
            async for _chunk in _raw_stream:
                if not _chunk or _chunk.strip() == "":
                    continue
                if _chunk.startswith("data: "):
                    _data_str = _chunk[6:].strip()
                    if _data_str == "[DONE]":
                        continue
                    try:
                        _data = json.loads(_data_str)
                        _formatted = _response_builder.format_for_client(_data)

                        _pending_thinking = (
                            _response_builder.get_pending_thinking_summary()
                        )
                        if _pending_thinking:
                            async for _summary_chunk in stream_summarize_thinking(
                                _pending_thinking,
                                litellm_base_url=tenant_config.litellm_proxy_url,
                                api_key=tenant_config.litellm_api_key or "",
                                activity_entries=activity_log.drain(),
                            ):
                                yield _response_builder.format_sse_event(
                                    {
                                        "type": "reasoning_content",
                                        "content": _summary_chunk,
                                    }
                                )

                        if _formatted:
                            for _sse_event in _response_builder.buffer_content_event(_formatted):
                                yield _sse_event
                    except json.JSONDecodeError:
                        continue
        except Exception as _stream_err:
            logger.error(
                f"LLM stream error for tenant {tenant_id}: {_stream_err}",
                exc_info=True,
            )

        # Safety net: force-complete thinking buffer if stream ended without
        # an explicit thinking-complete signal.
        if (
            _response_builder.context.thinking_display_mode == "summarized"
            and _response_builder.context.raw_thinking_buffer
            and not _response_builder.context.thinking_complete
        ):
            _response_builder.context.thinking_complete = True

        _pending_thinking_final = _response_builder.get_pending_thinking_summary()
        if _pending_thinking_final:
            async for _summary_chunk in stream_summarize_thinking(
                _pending_thinking_final,
                litellm_base_url=tenant_config.litellm_proxy_url,
                api_key=tenant_config.litellm_api_key or "",
                activity_entries=activity_log.drain(),
            ):
                yield _response_builder.format_sse_event(
                    {
                        "type": "reasoning_content",
                        "content": _summary_chunk,
                    }
                )

        # Flush any remaining buffered content
        for _flush_event in _response_builder.flush_content_buffer():
            yield _flush_event

        _full_content = _response_builder.get_full_content()
        logger.info(
            f"[PLANNING] Workflow {wf.id} — full LLM response content ({len(_full_content)} chars)"
        )
        logger.debug(
            f"[PLANNING_CONTENT] Full response preview (first 500 chars):\n{_full_content[:500]}..."
        )

        # Inject workflow_id tag so future requests can recover it.
        _wf_id_tag = f"\n<!-- workflow_id: `{wf.id}` -->"
        yield _response_builder.format_sse_event({"type": "content", "content": _wf_id_tag})

        # ── Post-stream state detection ───────────────────────────────────────
        _plan_steps_current = self._plan_parser.try_extract_plan_steps(_full_content)
        _has_context_form = (
            self._form_extractor.extract_context_gathering(_full_content) is not None
        )
        _has_existing_plan = wf.plan is not None

        if _plan_steps_current:
            logger.info(
                f"[PLANNING] Workflow {wf.id} — extracted {len(_plan_steps_current)} steps from LLM response"
            )
            phase_counts: dict[str, int] = {}
            for step in _plan_steps_current:
                phase = step.get("Phase", "Unknown")
                phase_counts[phase] = phase_counts.get(phase, 0) + 1
            logger.info(f"[PLANNING] Phase distribution: {dict(sorted(phase_counts.items()))}")
        else:
            logger.info(
                f"[PLANNING] Workflow {wf.id} — no plan steps extracted from LLM response"
            )

        async def _run_agent_matching_and_embed(plan_steps):
            """Run agent matching and return (payload_dict, hidden_comment_str)."""
            # Use workflow_type as the authoritative signal for namespace selection.
            _ns_filter = None
            return await self._plan_parser.run_agent_matching_and_embed(
                plan_steps=plan_steps,
                workflow_id=wf.id,
                tenant_id=tenant_id,
                previous_payload=wf.execution_payload,
                namespace_filter=_ns_filter,
            )

        if wf.state == WorkflowState.THINKING:
            if _plan_steps_current and _has_context_form and wf.execution_payload is None:
                # ── DRAFT: first planning turn ────────────────────────────────
                _draft_validation = await self._plan_parser.build_validated_plan(
                    _plan_steps_current, _full_content
                )
                if _draft_validation.has_hard_errors:
                    logger.warning(
                        "[PLANNING] Workflow %s — DRAFT plan has hard validation errors "
                        "(non-blocking at draft stage): %s",
                        wf.id,
                        [
                            r.message
                            for r in _draft_validation.validation_results
                            if r.severity.value == "ERROR"
                        ],
                    )
                else:
                    logger.info(
                        "[PLANNING] Workflow %s — DRAFT plan passed validation (%d steps, %d results)",
                        wf.id,
                        len(_plan_steps_current),
                        len(_draft_validation.validation_results),
                    )
                logger.info(
                    "[PLANNING] Workflow %s — DRAFT plan (%d steps), "
                    "no existing plan → running agent matching, showing draft, THINKING",
                    wf.id,
                    len(_plan_steps_current),
                )
                wf.plan = _draft_validation
                yield emitter.matching_started()
                _draft_payload, _draft_comment = await _run_agent_matching_and_embed(
                    _plan_steps_current
                )
                if _draft_payload:
                    yield emitter.matching_completed(
                        step_count=len(_draft_payload.get("matches", []))
                    )
                if _draft_comment:
                    yield _response_builder.format_sse_event(
                        {"type": "content", "content": _draft_comment}
                    )
                    logger.info(
                        "[PLANNING] Workflow %s — draft payload embedded, staying THINKING",
                        wf.id,
                    )
                self._result.eval_phase = EvaluationPhase.INDICATIVE
                self._result.eval_pending = True
                self._result.eval_with_context = _full_content
                if _draft_payload:
                    # Check for adaptive agent assignments FIRST, before emitting any events
                    adaptive_agent_steps = []
                    for match in _draft_payload.get("matches", []):
                        primary_agent = match.get("primaryAgent") or {}
                        agent_id = primary_agent.get("agentId", "")
                        if agent_id and "adaptive-agent" in agent_id.lower():
                            step_number = match.get("stepNumber", "")
                            step_name = match.get("stepName", "")
                            adaptive_agent_steps.append({
                                "stepNumber": step_number,
                                "stepName": step_name
                            })
                    
                    # Emit indicative_journey_ready event
                    _ij_event: dict = {
                        "type": "event",
                        "eventName": "indicative_journey_ready",
                        "eventStatus": "ready",
                        "eventMessage": "Indicative journey ready with agent matching",
                        "data": {
                            "workflow_id": wf.id,
                            "execution_payload": _draft_payload,
                        },
                    }
                    yield f"data: {json.dumps(_ij_event)}\n\n"
                    logger.info(
                        "[PLANNING] Workflow %s — indicative_journey_ready emitted (%d matches)",
                        wf.id,
                        len(_draft_payload.get("matches", [])),
                    )

                    # Immediately emit adaptive agent notification if needed (while stream is guaranteed open)
                    if adaptive_agent_steps:
                        if len(adaptive_agent_steps) == 1:
                            step = adaptive_agent_steps[0]
                            info_message = (
                                f"ℹ️ **Adaptive Agent Assignment**: The system has assigned an adaptive agent "
                                f"to **Step {step['stepNumber']}: {step['stepName']}**. "
                                f"For optimal performance, we recommend creating a specialized agent tailored "
                                f"to this step's requirements. Click the agent icon to begin building your custom agent."
                            )
                            step_summary = f"Step {step['stepNumber']}"
                        else:
                            step_list = ", ".join([f"Step {s['stepNumber']}" for s in adaptive_agent_steps])
                            info_message = (
                                f"ℹ️ **Adaptive Agent Assignment**: The system has assigned adaptive agents "
                                f"to {len(adaptive_agent_steps)} steps ({step_list}). "
                                f"For optimal performance, we recommend creating specialized agents tailored "
                                f"to each step's requirements. Click the agent icon on each step to begin building your custom agents."
                            )
                            step_summary = step_list
                        
                        _adaptive_info_event = {
                            "type": "event",
                            "eventName": "adaptive_agent_notification",
                            "eventStatus": "info",
                            "eventMessage": info_message,
                            "data": {
                                "workflow_id": wf.id,
                                "adaptive_agent_steps": adaptive_agent_steps
                            }
                        }
                        yield f"data: {json.dumps(_adaptive_info_event)}\n\n"
                        logger.info(
                            "[PLANNING] Adaptive agent notification sent for steps: %s",
                            step_summary
                        )
                    
                    _agent_hint = _build_agent_assignment_hint(_draft_payload)
                    if _agent_hint:
                        yield _response_builder.format_sse_event(
                            {"type": "reasoning_content", "content": _agent_hint + "\n"}
                        )

            elif _plan_steps_current:
                # ── FINAL / REVISED PLAN ──────────────────────────────────────
                logger.info(
                    "[PLANNING] Workflow %s — FINAL/REVISED plan (%d steps), "
                    "existing plan present, no form → validating before agent matching",
                    wf.id,
                    len(_plan_steps_current),
                )
                _validated_plan = await self._plan_parser.build_validated_plan(
                    _plan_steps_current, _full_content
                )
                if _validated_plan.has_hard_errors:
                    logger.warning(
                        "[PLANNING] Workflow %s — validation blocked PLAN_READY: %s",
                        wf.id,
                        [
                            result.message
                            for result in _validated_plan.validation_results
                            if result.severity.value == "ERROR"
                        ],
                    )
                    _validation_message = self._plan_parser.format_validation_errors(
                        _validated_plan
                    )
                    if _validation_message:
                        yield _response_builder.format_sse_event(
                            {"type": "content", "content": _validation_message}
                        )
                    yield emitter.thinking_in_progress()
                    yield _response_builder.build_stream_end_event()
                    yield "data: [DONE]\n\n"
                    return

                yield emitter.matching_started()
                _final_payload, _final_comment = await _run_agent_matching_and_embed(
                    _plan_steps_current
                )
                if _final_comment:
                    yield _response_builder.format_sse_event(
                        {"type": "content", "content": _final_comment}
                    )
                if _final_payload:
                    # Check for adaptive agent assignments FIRST, before emitting events
                    adaptive_agent_steps = []
                    for match in _final_payload.get("matches", []):
                        primary_agent = match.get("primaryAgent") or {}
                        agent_id = primary_agent.get("agentId", "")
                        if agent_id and "adaptive-agent" in agent_id.lower():
                            step_number = match.get("stepNumber", "")
                            step_name = match.get("stepName", "")
                            adaptive_agent_steps.append({
                                "stepNumber": step_number,
                                "stepName": step_name
                            })
                    
                    # Emit matching_completed event
                    yield emitter.matching_completed(
                        step_count=len(_final_payload.get("matches", []))
                    )
                    
                    # Immediately emit adaptive agent notification if needed (while stream is guaranteed open)
                    if adaptive_agent_steps:
                        if len(adaptive_agent_steps) == 1:
                            step = adaptive_agent_steps[0]
                            info_message = (
                                f"ℹ️ **Adaptive Agent Assignment**: The system has assigned an adaptive agent "
                                f"to **Step {step['stepNumber']}: {step['stepName']}**. "
                                f"For optimal performance, we recommend creating a specialized agent tailored "
                                f"to this step's requirements. Click the agent icon to begin building your custom agent."
                            )
                            step_summary = f"Step {step['stepNumber']}"
                        else:
                            step_list = ", ".join([f"Step {s['stepNumber']}" for s in adaptive_agent_steps])
                            info_message = (
                                f"ℹ️ **Adaptive Agent Assignment**: The system has assigned adaptive agents "
                                f"to {len(adaptive_agent_steps)} steps ({step_list}). "
                                f"For optimal performance, we recommend creating specialized agents tailored "
                                f"to each step's requirements. Click the agent icon on each step to begin building your custom agents."
                            )
                            step_summary = step_list
                        
                        _adaptive_info_event = {
                            "type": "event",
                            "eventName": "adaptive_agent_notification",
                            "eventStatus": "info",
                            "eventMessage": info_message,
                            "data": {
                                "workflow_id": wf.id,
                                "adaptive_agent_steps": adaptive_agent_steps
                            }
                        }
                        yield f"data: {json.dumps(_adaptive_info_event)}\n\n"
                        logger.info(
                            "[PLANNING] Adaptive agent notification sent for steps: %s",
                            step_summary
                        )
                    
                    _agent_hint = _build_agent_assignment_hint(_final_payload)
                    if _agent_hint:
                        yield _response_builder.format_sse_event(
                            {"type": "reasoning_content", "content": _agent_hint + "\n"}
                        )
                    planning_svc.store_execution_payload(wf.id, _final_payload)
                    planning_svc.attach_plan_stay_thinking(wf.id, plan=_validated_plan)
                    logger.info(
                        "[PLANNING] Workflow %s — plan attached, staying THINKING for direct approval",
                        wf.id,
                    )
                    # Derive conversation title
                    _conv_title: str | None = None
                    _llm_title_event = self._form_extractor.extract_conversation_title(
                        _full_content
                    )
                    if _llm_title_event:
                        _conv_title = _llm_title_event.get("title")
                        logger.info(
                            "[CONV_TITLE] Workflow %s — title from LLM ConversationTitle: %r",
                            wf.id,
                            _conv_title,
                        )
                    elif context_result is not None and context_result.selected_sa:
                        _conv_title = _sa_slug_to_title(context_result.selected_sa)
                        logger.info(
                            "[CONV_TITLE] Workflow %s — title from SA slug %r: %r",
                            wf.id,
                            context_result.selected_sa,
                            _conv_title,
                        )
                    elif context_result is not None and context_result.conversation_title:
                        _conv_title = context_result.conversation_title
                        logger.info(
                            "[CONV_TITLE] Workflow %s — title from context steps: %r",
                            wf.id,
                            _conv_title,
                        )
                    else:
                        logger.info(
                            "[CONV_TITLE] Workflow %s — no title source available; omitting",
                            wf.id,
                        )
                    yield emitter.awaiting_review_started(
                        message="Your Proposed Journey Plan is ready for review",
                        conversation_title=_conv_title,
                    )
                    logger.info(
                        "[CONV_TITLE] Workflow %s — awaiting_review_started emitted "
                        "with conversation_title=%r",
                        wf.id,
                        _conv_title,
                    )
                    self._result.eval_phase = EvaluationPhase.REFINED
                    self._result.eval_pending = True
                    self._result.eval_with_context = _full_content
                else:
                    logger.warning(
                        "[PLANNING] Workflow %s — agent matching failed on final plan, "
                        "staying THINKING",
                        wf.id,
                    )
                    yield emitter.thinking_in_progress()

            else:
                # ── THINKING: context gathering or mid-conversation ────────────
                if _has_context_form:
                    logger.info(
                        "[PLANNING] Workflow %s — context form in response, staying THINKING",
                        wf.id,
                    )
                else:
                    logger.info(
                        "[PLANNING] Workflow %s — no plan steps / no form, staying THINKING",
                        wf.id,
                    )
                yield emitter.thinking_in_progress()

        # ── Evaluation trigger ────────────────────────────────────────────────
        _eval_enabled = os.getenv("EVAL_MODE", "false").lower() == "true"
        if (
            _eval_enabled
            and self._result.eval_pending
            and request.chat_id
            and self._result.eval_phase
            and self._result.eval_with_context
        ):
            asyncio.create_task(
                get_evaluation_service().run_evaluation(
                    chat_id=request.chat_id,
                    phase=self._result.eval_phase,
                    raw_user_messages=raw_eval_messages,
                    with_context_output=self._result.eval_with_context,
                    model=eval_model,
                    tenant_config=tenant_config,
                )
            )
            yield _response_builder.format_sse_event(
                {
                    "type": "evaluation_triggered",
                    "evaluation_pending": True,
                    "evaluation_phase": self._result.eval_phase.value,
                    "chat_id": request.chat_id,
                }
            )
            logger.info(
                "[EVAL] Background evaluation task started — phase=%s chat_id=%s",
                self._result.eval_phase.value,
                request.chat_id,
            )

        yield _response_builder.build_stream_end_event()
        yield "data: [DONE]\n\n"
