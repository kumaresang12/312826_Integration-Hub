"""
M1 Planning Handler

Owns the M1-specific context preparation for each planning turn:
- Scoping Q&A context injection into request messages
- Enterprise Memory retrieval via ContextBuilderService
- EM signal handling (EM_UNAVAILABLE / EM_NO_MATCH / entitlement)
- Plan anchor injection: M1 seed (Turn 1) or edit anchor (Turn 2+)
- Ask→Planning handoff block injection

Yields SSE chunks only in error/abort paths (EM signal fallback, entitlement
rejection).  On the normal path it yields just the `journey_source` event and
returns; the caller then falls through to PlanningStreamHandler.
"""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from helpers.event_builder import EventBuilder
from helpers.stream_response_builder import StreamResponseBuilder
from models.chat_completion import ChatMessage
from models.context_builder import JourneyPhase
from services.context_builder_service import detect_journey_phase
from services.document_processor import DocumentProcessor

if TYPE_CHECKING:
    from models.context_builder import ContextBuildResult
    from models.chat_completion import ChatCompletionRequest
    from models.tenant_config import TenantConfig
    from services.context_builder_service import ContextBuilderService
    from services.document_processor import DocumentProcessor as DocumentProcessorType
    from services.ask_session import AskSessionStore
    from services.scoping_session import ScopingSession

logger = logging.getLogger(__name__)


class M1PlanningHandler:
    """Prepares M1 request context before handing off to PlanningStreamHandler.

    Call ``prepare_context()`` and iterate over any yielded SSE chunks.
    After the loop, check ``should_abort()``; if False, read ``get_context_result()``
    and continue to PlanningStreamHandler.
    """

    def __init__(
        self,
        context_builder: ContextBuilderService,
        doc_processor: DocumentProcessorType,
        ask_sessions: AskSessionStore,
    ) -> None:
        self._context_builder = context_builder
        self._doc_processor = doc_processor
        self._ask_sessions = ask_sessions
        self._context_result: ContextBuildResult | None = None
        self._abort: bool = False

    def get_context_result(self) -> ContextBuildResult | None:
        """Return the EM context result from the most recent ``prepare_context()`` call."""
        return self._context_result

    def should_abort(self) -> bool:
        """True when ``prepare_context()`` already sent the full SSE response (abort turn)."""
        return self._abort

    async def prepare_context(
        self,
        *,
        request: ChatCompletionRequest,
        wf,
        scope_session: ScopingSession | None,
        workflow_doc_context: dict,
        tenant_id: str,
        tenant_config: TenantConfig,
        transaction_id: str | None,
        product_caller: str | None,
        subject_token: str | None,
        last_user_msg: str,
        skill_already_injected: bool,
        replan_mode: bool,
    ) -> AsyncIterator[str]:
        """Prepare request context for the planning turn.

        Yields SSE chunks only when the turn must be aborted early (EM signal
        or entitlement failure).  On the normal path yields exactly one SSE
        event (``journey_source``) and returns without setting abort.
        """
        self._context_result = None
        self._abort = False

        # ── Scoping context injection (first planning turn only) ──────────────
        _em_query_injected = False
        _enriched_query = last_user_msg
        if scope_session is not None and scope_session.qa_turns and wf.plan is None:
            _ctx_block = scope_session.build_context_block()
            if _ctx_block:
                request.messages.append(
                    ChatMessage(role="system", content=_ctx_block)
                )
                logger.info(
                    "[SCOPING] Injected context block (%d chars, %d Q&A turns) — wf=%s",
                    len(_ctx_block), len(scope_session.qa_turns), wf.id,
                )
            # Use routing_reason as the EM search base when available — it contains
            # the scope router's clean intent summary (e.g. "vulnerability management
            # maturity assessment for GSK"), which is far more descriptive than the
            # current turn message (which may be a short confirmation like "yes" or
            # "build me a journey for this").
            # However, if the user has sent a new substantive message (> 30 chars),
            # prefer it over a stale routing_reason from a previous EM_NO_MATCH attempt.
            _routing_reason = scope_session.routing_reason.strip()
            _em_base = (
                last_user_msg
                if len(last_user_msg.strip()) > 30
                else _routing_reason or last_user_msg
            )
            _enriched_query = scope_session.enrich_search_query(_em_base)
            if _enriched_query != last_user_msg:
                request.messages.append(
                    ChatMessage(role="user", content=_enriched_query)
                )
                _em_query_injected = True
                logger.info(
                    "[SCOPING] Injected enriched EM query (%d chars) — wf=%s",
                    len(_enriched_query), wf.id,
                )

        # ── Enterprise Memory retrieval ───────────────────────────────────────
        _journey_phase = detect_journey_phase(
            replan_mode=replan_mode,
            workflow=wf,
            messages=request.messages,
        )
        _context_result: ContextBuildResult | None = None
        _em_exception = False
        if self._context_builder.should_retrieve(_journey_phase):
            try:
                _context_result = await self._context_builder.build_context_with_metadata(
                    messages=request.messages,
                    phase=_journey_phase,
                    subject_token=subject_token,
                    tenant_config=tenant_config,
                    transaction_id=transaction_id,
                    product_caller=product_caller,
                    allowed_context_sources=request.allowed_context_sources,
                )
                if _context_result.formatted_context:
                    DocumentProcessor.inject_journey_context(
                        request, _context_result.formatted_context
                    )
                    logger.info(
                        "[CONTEXT_BUILDER] Journey context injected — phase=%s, chars=%d, has_sa_plan=%s",
                        _journey_phase.value,
                        len(_context_result.formatted_context),
                        _context_result.has_sa_plan,
                    )
            except Exception as exc:
                logger.error(
                    "[CONTEXT_BUILDER] Failed for phase=%s: %s",
                    _journey_phase.value,
                    exc,
                    exc_info=True,
                )
                # Do not fall back to LLM-only when EM retrieval fails.
                # The planning turn should stop with an explicit EM-unavailable signal.
                _em_exception = True
                _context_result = None

        # Remove the temporary enriched-query message now that EM retrieval is done.
        if _em_query_injected:
            for _i in range(len(request.messages) - 1, -1, -1):
                if (
                    request.messages[_i].role == "user"
                    and request.messages[_i].content == _enriched_query
                ):
                    del request.messages[_i]
                    break

        self._context_result = _context_result

        # ── EM signal detection ───────────────────────────────────────────────
        # Only "em_unreachable" and "no_match" reasons can be returned here.
        # "not_entitled" is handled upstream in the classification gate before
        # prepare_context() is ever called — it is unreachable here.
        _em_signal: str | None = None
        if _journey_phase == JourneyPhase.INDICATIVE_JOURNEY and _em_exception:
            _em_signal = "[EM_UNAVAILABLE]"
            logger.warning(
                "[CONTEXT_BUILDER] EM retrieval raised exception for indicative_journey — injecting %s signal",
                _em_signal,
            )
        if _journey_phase == JourneyPhase.INDICATIVE_JOURNEY and _context_result is not None:
            if _context_result.retrieval_failed:
                reason = _context_result.retrieval_failure_reason
                _em_signal = (
                    "[EM_UNAVAILABLE]"
                    if reason == "em_unreachable"
                    else "[EM_NO_MATCH]"
                )
                logger.warning(
                    "[CONTEXT_BUILDER] EM retrieval failed for indicative_journey "
                    "(reason=%s) — injecting %s signal",
                    reason,
                    _em_signal,
                )
            elif _context_result.method_one_retrieval and not _context_result.has_sa_plan:
                # EM was reachable and returned data (chunks) but no sa_plan.
                # Do NOT inject [EM_NO_MATCH] — retrieval did not fail.  The LLM
                # will generate the plan from its own knowledge (or whatever
                # context was injected above) without being blocked by the signal.
                logger.info(
                    "[CONTEXT_BUILDER] Method1 returned no sa_plan for indicative_journey "
                    "but retrieval succeeded — proceeding without fallback signal"
                )

        if _em_signal is not None:
            # No LLM fallback: stop this turn when EM is unavailable or has no match.
            _user_msg = (
                "I'm sorry, I'm unable to process your request right now. The Reinvention AI "
                "knowledge base is currently unreachable, so I cannot generate a journey plan. "
                "Please try again in a few moments, or contact support if the issue persists."
                if _em_signal == "[EM_UNAVAILABLE]"
                else "I wasn't able to find a relevant methodology for your request in our knowledge "
                "base. This topic may be outside the scope of our current enterprise transformation "
                "capabilities. Please try rephrasing your request around a supported area (e.g. "
                "cloud migration, mainframe modernisation, SAP implementation, code migration, "
                "or greenfield development) or contact support if you believe this should be covered."
            )
            logger.warning(
                "[M1_HANDLER] EM signal %s — aborting planning turn for %s (LLM fallback disabled)",
                _em_signal,
                wf.id if wf else "unknown",
            )
            _stream_end = EventBuilder.create_stream_end_event(
                tenant_id=tenant_id,
                transaction_id=transaction_id,
                session_id=getattr(request, "session_id", None),
                product_caller=product_caller,
                is_task_complete=True,
                task_name="planning",
                task_response="error",
                total_chunks=1,
                total_time_ms=0,
                total_characters=len(_user_msg),
            )
            yield f"data: {json.dumps({'type': 'content', 'content': _user_msg})}\n\n"
            yield f"data: {json.dumps(_stream_end)}\n\n"
            yield "data: [DONE]\n\n"
            self._abort = True
            return

        # ── journey_source event ──────────────────────────────────────────────
        if _context_result is not None and _context_result.method_one_retrieval:
            # When retrieval succeeded (not failed) but produced no sa_plan,
            # EM still contributed context — report source as Method1.
            # Only report LLM when retrieval actually failed (no EM data at all).
            _event_source = (
                "LLM" if _context_result.retrieval_failed else "Method1"
            )
            _journey_source_event = {
                "type": "event",
                "eventName": "journey_source",
                "eventSource": _event_source,
                "data": {
                    "phase": _journey_phase.value,
                    "has_sa_plan": _context_result.has_sa_plan,
                    "selected_sa": _context_result.selected_sa,
                    "sa_plan_steps": (
                        len(_context_result.sa_plan) if _context_result.sa_plan else 0
                    ),
                },
            }
            yield f"data: {json.dumps(_journey_source_event)}\n\n"
            logger.info(
                "[CONTEXT_BUILDER] journey_source event emitted — eventSource=%s, has_sa_plan=%s",
                _event_source,
                _context_result.has_sa_plan,
            )

        # ── Document processing + skill injection ─────────────────────────────
        await self._doc_processor.process_documents(request, tenant_config, subject_token)
        if not skill_already_injected:
            self._doc_processor.inject_passthrough_prompt(request)

        # ── Plan anchor injection ─────────────────────────────────────────────
        if (
            wf.plan is None
            and _context_result is not None
            and _context_result.condensed_steps
        ):
            # Turn 1 — seed anchor from M1 condensed steps
            _anchor_block = (
                "[METHOD1 PLAN — ENRICH ONLY]\n"
                "The following plan structure comes from our enterprise knowledge base "
                "and is the canonical source of truth. Use the user's message and any "
                "uploaded documents to enrich step names and descriptions where "
                "directly supported. Do not restructure phases, reorder steps, or "
                "rename anything that is not explicitly supported by the provided "
                "context. Return the full plan in the same JSON array format.\n"
                "CRITICAL: Your enrichment MUST be written inside the \"Description\" "
                "field of each JSON step object. The Description field is what gets "
                "rendered in the final plan output — any client-specific detail "
                "(regulatory requirements, threat actors, technology names, constraints) "
                "that appears only in your narrative text will NOT appear in the plan. "
                "Put it in the JSON Description field or it will be lost.\n\n"
                "```json\n"
                + json.dumps(_context_result.condensed_steps, indent=2)
                + "\n```"
            )
            _doc_ctx_m1 = workflow_doc_context.get(wf.id)
            if _doc_ctx_m1:
                _anchor_block += (
                    "\n\n[CLIENT DOCUMENT CONTEXT]\n"
                    "The following content was uploaded by the user as client context. "
                    "Use it to enrich the step descriptions above with client-specific "
                    "detail (regulatory requirements, threat actors, environments, "
                    "constraints, technology names) where directly relevant to each step. "
                    "Do not restructure phases, reorder steps, or invent new steps from "
                    "this content.\n"
                    "---\n"
                    + _doc_ctx_m1
                )
                logger.info(
                    "[PLANNING] Client doc context appended to M1 anchor (%d chars) — wf=%s",
                    len(_doc_ctx_m1), wf.id,
                )
            DocumentProcessor.inject_journey_context(request, _anchor_block)
            logger.info(
                "[PLANNING] M1 seed anchor injected (%d steps) for Turn 1 — wf=%s",
                len(_context_result.condensed_steps),
                wf.id,
            )
        elif wf.plan is not None:
            # Turn 2+ — edit anchor from stored plan
            _plan_steps_for_anchor: list[dict] = []
            _step_counter = 0
            # Build UUID → step-number reverse map so Pre-Requisite uses
            # human-readable step numbers that the parser can resolve,
            # rather than raw UUIDs that get discarded on re-generation.
            _step_num_by_id: dict[str, str] = {}
            _cnt = 0
            for _ph in wf.plan.phases:
                _src: list = []
                if _ph.sub_phases:
                    for _sp in _ph.sub_phases:
                        _src.extend(_sp.steps)
                else:
                    _src.extend(_ph.steps)
                for _s in _src:
                    _cnt += 1
                    _step_num_by_id[_s.id] = _s.step_number or f"Step: {_cnt}"
            for _ph in wf.plan.phases:
                _steps_src: list = []
                if _ph.sub_phases:
                    for _sp in _ph.sub_phases:
                        _steps_src.extend(_sp.steps)
                else:
                    _steps_src.extend(_ph.steps)
                for _step in _steps_src:
                    _step_counter += 1
                    # Use step numbers (not UUIDs) so the parser can resolve
                    # dependencies correctly after IDs are regenerated.
                    if _step.depends_on:
                        _prereq_parts = [
                            _step_num_by_id.get(dep, dep)
                            for dep in _step.depends_on
                        ]
                        _prereq = ", ".join(_prereq_parts)
                    else:
                        _prereq = None
                    _plan_steps_for_anchor.append({
                        "Step No.": _step.step_number or f"Step: {_step_counter}",
                        "Phase": _ph.phase_name,
                        "Step Name": _step.step_name,
                        "Description": _step.step_description or _step.step_name,
                        "Pre-Requisite": _prereq,
                    })
            if _plan_steps_for_anchor:
                _anchor_block = (
                    "[CURRENT PLAN — EDIT MODE]\n"
                    "The following plan already exists. Apply ONLY the specific change "
                    "requested by the user. Do not rephrase, reorder, or rename any "
                    "steps that are not part of the requested change. Return the full "
                    "updated plan in the same JSON array format.\n"
                    "CRITICAL: Your enrichment MUST be written inside the \"Description\" "
                    "field of each JSON step object. The Description field is what gets "
                    "rendered in the final plan output — any client-specific detail "
                    "(regulatory requirements, threat actors, technology names, constraints) "
                    "that appears only in your narrative text will NOT appear in the plan. "
                    "Put it in the JSON Description field or it will be lost.\n\n"
                    "```json\n"
                    + json.dumps(_plan_steps_for_anchor, indent=2)
                    + "\n```"
                )
                _doc_ctx_edit = workflow_doc_context.get(wf.id)
                if _doc_ctx_edit:
                    _anchor_block += (
                        "\n\n[CLIENT DOCUMENT CONTEXT]\n"
                        "The following content was uploaded by the user as client context. "
                        "Use it to enrich the step descriptions above with client-specific "
                        "detail (regulatory requirements, threat actors, environments, "
                        "constraints, technology names) where directly relevant to each step. "
                        "Do not restructure phases, reorder steps, or invent new steps from "
                        "this content.\n"
                        "---\n"
                        + _doc_ctx_edit
                    )
                    logger.info(
                        "[PLANNING] Client doc context appended to edit anchor (%d chars) — wf=%s",
                        len(_doc_ctx_edit), wf.id,
                    )
                DocumentProcessor.inject_journey_context(request, _anchor_block)
                logger.info(
                    "[PLANNING] Edit anchor injected (%d steps) for refinement turn — wf=%s",
                    len(_plan_steps_for_anchor),
                    wf.id,
                )

        # ── Ask→Planning handoff ──────────────────────────────────────────────
        _planning_chat_id = request.chat_id
        _planning_conv_id = getattr(request, "conversation_id", None)
        logger.info(
            "[ASK_SESSION] Planning handoff lookup — chat_id=%s conv_id=%s store_keys=%s",
            _planning_chat_id,
            _planning_conv_id,
            list(self._ask_sessions._sessions.keys()),
        )
        _ask_handoff_session = self._ask_sessions.get(
            tenant_id,
            _planning_chat_id,
            _planning_conv_id,
        )
        if _ask_handoff_session is not None:
            _handoff_block = _ask_handoff_session.build_handoff_block()
            if _handoff_block:
                DocumentProcessor.inject_journey_context(request, _handoff_block)
                logger.info(
                    "[ASK_SESSION] Handoff block injected into Planning — "
                    "turns=%d, sa_history=%s",
                    len(_ask_handoff_session.turns),
                    _ask_handoff_session.selected_sa_history,
                )
        # Normal path: no abort, context_result available via get_context_result()
