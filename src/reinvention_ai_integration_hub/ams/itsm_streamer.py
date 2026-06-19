"""
itsm_streamer
=============

Standalone async generator that streams a chat response built from a
pre-built AMS/ITSM journey template.

Call ``stream_from_itsm_template()`` instead of the LLM plan-generation path
whenever ``MethodOneTemplateService.fetch_template()`` returns a non-None
result on Turn 1 of an ITSM conversation.

This module has **no dependency on JourneyBuilderService** and can be tested
and extended independently.  When the Method One API integration is ready,
only ``ams/template_service.py`` needs to change — this file is unaffected.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from collections.abc import AsyncIterator

from core.planning_orchestrator import AgentActivityEmitter
from helpers.event_builder import EventBuilder
from models.chat_completion import ChatCompletionRequest
from models.planning import Workflow
from services.execution_service_client import get_execution_service_client
from utils.control_team_event_emitter import emit_control_team_event

logger = logging.getLogger(__name__)


async def stream_from_itsm_template(
    *,
    template: dict,
    request: ChatCompletionRequest,
    wf: Workflow,
    tenant_id: str,
    transaction_id: str | None,
    product_caller: str | None,
    subject_token: str | None,
    journey_metadata: dict,
) -> AsyncIterator[str]:
    """Stream a chat response built from a pre-built ITSM journey template.

    Replaces the LLM plan generation + agent matching path for ITSM mode when
    a template is available.  Emits the same SSE events as the normal LLM path
    so the UI receives a seamless experience:

    1. ``journey_source`` — ``eventSource: "JourneyTemplate"`` with template metadata.
    2. ``stream_start`` event.
       (``thinking_started`` is emitted by the caller **before** this function
        is entered — do not emit it again here.)
    3. Welcome message content chunk.
    4. Phase headers + step name / description content chunks.
    5. Hidden ``<!-- workflow_id: `j-xxx` -->`` marker.
    6. Hidden ``<!-- EXECUTION_PAYLOAD ... -->`` marker.
    7. ``attach_plan()`` + ``set_indicative_context()`` Temporal calls.
    8. ``thinking_completed``, ``planning_started``, ``planning_completed``,
       ``awaiting_review_started`` agent activity badges.
    9. ``execution_payload_ready`` event.
    10. Incident-number ask (if no ``INC\\d{5,}`` already in chat history).
    11. ``stream_end`` / ``[DONE]``.

    Agent matching is bypassed — the template already carries
    ``primaryAgent`` / ``secondaryAgents`` / ``primaryScore`` for every step.

    Parameters
    ----------
    template:
        Full template dict from ``MethodOneTemplateService.fetch_template()``.
    request:
        The current chat completion request.
    wf:
        The newly-created ``Workflow`` object (``wf.id`` is the journey ID).
    tenant_id:
        Tenant identifier for Temporal and SSE metadata.
    transaction_id:
        Correlation ID forwarded to ``stream_start`` / ``stream_end``.
    product_caller:
        Caller identifier forwarded to ``stream_start`` / ``stream_end``.
    subject_token:
        Bearer token forwarded to the execution-service client calls.
    journey_metadata:
        ITSM-level metadata dict already built by the caller (repo coords, etc.).
    """
    _tpl_start = time.time()

    _planning_svc = get_execution_service_client()
    _planning_tenant_id = tenant_id
    _planning_token: str | None = subject_token
    _emitter = AgentActivityEmitter(workflow_id=wf.id)

    # ── Resolve model ──────────────────────────────────────────────────
    model_from_env = os.getenv("CHAT_MODEL", "auto")
    request.model = request.model or model_from_env

    # ── Extract template fields ────────────────────────────────────────
    execution_payload_raw: dict = template.get("execution_payload", {})
    phases: list[dict] = execution_payload_raw.get("phases", [])

    # Non-payload template fields emitted as Method One metadata
    _template_meta: dict = {
        k: v
        for k, v in template.items()
        if k != "execution_payload"
    }

    # Augment execution_payload metadata with journey-level ITSM coords
    _ep_metadata: dict = dict(execution_payload_raw.get("metadata") or {})
    if journey_metadata:
        _ep_metadata = {**journey_metadata, **_ep_metadata}

    # Build the final payload to store in Temporal (phases format — the
    # PlanNormalizer in the execution service converts it at execute time).
    _payload_for_attach: dict = {
        "metadata": _ep_metadata,
        "phases": phases,
    }

    # Build a matches-format copy for embedding in conversation history so
    # _extract_matching_payload() can recover it on the "approve" turn.
    _matches_payload: dict = {
        "matches": phases,
        "metadata": _ep_metadata,
    }

    # ── 1. Emit journey_source event (Method1) ─────────────────────────
    _flow_name: str = getattr(request, "active_skill", None) or "itsm_engineering"
    _journey_source_event: dict = {
        "type": "event",
        "eventName": "journey_source",
        "eventSource": "JourneyTemplate",
        "flow_name": _flow_name,
        "data": {
            "phase": "INDICATIVE_JOURNEY",
            "has_sa_plan": True,
            "selected_sa": template.get("template_name"),
            "sa_plan_steps": len(phases),
            **_template_meta,
        },
    }
    yield f"data: {json.dumps(_journey_source_event)}\n\n"
    logger.info(
        "[ITSM_TEMPLATE] journey_source emitted — eventSource=JourneyTemplate, "
        "flow_name=%s, steps=%d, wf_id=%s",
        _flow_name,
        len(phases),
        wf.id,
    )

    # NOTE: thinking_started() is already emitted by the caller
    # (chat_completion_stream) before this generator is entered.
    # Do NOT emit it again here.

    # ── 2. stream_start event ──────────────────────────────────────────
    yield f"data: {json.dumps(EventBuilder.create_stream_start_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, model=request.model, chat_id=getattr(request, 'chat_id', None)))}\n\n"

    # ── 3. Stream welcome message ──────────────────────────────────────
    _ITSM_WELCOME = (
        "Welcome! I'm here to help you resolve your ITSM incident. "
        "I'll guide you through ticket analysis, identify similar past "
        "resolutions, and help implement the fix with your approval. "
        "Let's get started!\n\n"
    )
    yield f"data: {json.dumps({'type': 'content', 'content': _ITSM_WELCOME})}\n\n"

    # ── 4. Stream phases/steps markdown ───────────────────────────────
    _seen_phases: list[str] = []
    _markdown_chunks: list[str] = []
    for _step in phases:
        _phase_name: str = _step.get("phase", "")
        if _phase_name and _phase_name not in _seen_phases:
            _seen_phases.append(_phase_name)
            _phase_desc: str = _step.get("phase_description", "")
            _phase_md = f"\n**{_phase_name}**"
            if _phase_desc:
                _phase_md += f"\n{_phase_desc}"
            _phase_md += "\n"
            yield f"data: {json.dumps({'type': 'content', 'content': _phase_md})}\n\n"
            _markdown_chunks.append(_phase_md)

        _step_name: str = _step.get("step_name", "")
        _step_desc: str = _step.get("step_description", "")
        _step_num: str = _step.get("stepNumber", "")
        _step_md = f"\n- **{_step_num}: {_step_name}**"
        if _step_desc:
            _step_md += f"\n  {_step_desc}"
        _step_md += "\n"
        yield f"data: {json.dumps({'type': 'content', 'content': _step_md})}\n\n"
        _markdown_chunks.append(_step_md)

    # ── 5. Embed hidden metadata markers ──────────────────────────────
    # workflow_id marker — enables _extract_workflow_id_from_context() on
    # subsequent turns so "approve" / "execute" intents resolve the correct
    # journey without prompting the user.
    _wf_id_tag = f"\n<!-- workflow_id: `{wf.id}` -->"
    yield f"data: {json.dumps({'type': 'content', 'content': _wf_id_tag})}\n\n"

    # EXECUTION_PAYLOAD HTML comment — enables _extract_matching_payload()
    # to recover the payload on the "approve" turn.  Uses matches format so
    # the extractor's "matches" key check passes.
    _ep_json = json.dumps(_matches_payload)
    _ep_comment = f"\n\n<!-- EXECUTION_PAYLOAD ```json\n{_ep_json}\n``` -->"
    yield f"data: {json.dumps({'type': 'content', 'content': _ep_comment})}\n\n"

    # ── 6. Attach plan to Temporal ────────────────────────────────────
    try:
        await _planning_svc.attach_plan(
            tenant_id=_planning_tenant_id,
            journey_id=wf.id,
            plan_data={
                "plan": {},
                "execution_payload": _payload_for_attach,
            },
            token=_planning_token,
        )
        logger.info(
            "[ITSM_TEMPLATE] attach_plan succeeded — wf_id=%s, steps=%d",
            wf.id,
            len(phases),
        )
    except Exception as _attach_exc:
        logger.error(
            "[ITSM_TEMPLATE] attach_plan failed for wf_id=%s: %s",
            wf.id,
            _attach_exc,
            exc_info=True,
        )

    # Persist indicative context so Turn 2+ retrieval decision skips
    # the Method One call correctly.
    try:
        await _planning_svc.set_indicative_context(
            tenant_id=_planning_tenant_id,
            journey_id=wf.id,
            context={
                "has_sa_plan": True,
                "selected_sa": template.get("template_name"),
                "method_one_retrieval": True,
            },
            token=_planning_token,
        )
    except Exception as _ctx_exc:
        logger.warning(
            "[ITSM_TEMPLATE] set_indicative_context failed: %s", _ctx_exc
        )

    # ── 7. Agent activity badges ──────────────────────────────────────
    yield _emitter.thinking_completed()
    yield _emitter.planning_started()
    yield _emitter.planning_completed(
        total_steps=len(phases),
        execution_payload=_matches_payload,
    )
    yield _emitter.awaiting_review_started()

    # ── 8. execution_payload_ready event ─────────────────────────────
    _ep_ready_event: dict = {
        "type": "event",
        "eventName": "execution_payload_ready",
        "eventStatus": "ready",
        "eventMessage": "Execution payload ready",
        "data": {
            "workflow_id": wf.id,
            "execution_payload": _matches_payload,
        },
    }
    yield f"data: {json.dumps(_ep_ready_event)}\n\n"

    # ── 9. Ask for incident number if not already in chat ─────────────
    _has_inc = any(
        re.search(
            r"\bINC\d{5,}\b",
            msg.content if isinstance(msg.content, str) else "",
            re.IGNORECASE,
        )
        for msg in request.messages
        if msg.role == "user"
    )
    if not _has_inc:
        # Emit as a JSON question form (same structure as journey_builder.md context
        # forms) so that detect_journey_phase() returns CONTEXT_GATHERING on Turn 2.
        # Plain text would leave phase=REFINED_JOURNEY and the Turn-2 intercept
        # in journey_builder_service.py would never fire.
        _ask_form = json.dumps({
            "question": "Could you share the ServiceNow incident number you'd like to resolve?",
            "options": [],
            "freeTextLabel": "Incident number (e.g., INC0012345)",
        })
        _ask_inc = f"\n\n```json\n{_ask_form}\n```"
        yield f"data: {json.dumps({'type': 'content', 'content': _ask_inc})}\n\n"

    # ── 10. stream_end + [DONE] ───────────────────────────────────────
    _full_text = (
        _ITSM_WELCOME
        + "".join(_markdown_chunks)
        + _wf_id_tag
        + _ep_comment
    )
    _elapsed_ms = int((time.time() - _tpl_start) * 1000)
    _stream_end_event = EventBuilder.create_stream_end_event(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        session_id=getattr(request, "session_id", None),
        product_caller=product_caller,
        is_task_complete=False,
        task_name="planning",
        task_response="awaiting_review",
        total_time_ms=_elapsed_ms,
        total_chunks=len(phases) + 2,
        total_characters=len(_full_text),
    )
    emit_control_team_event(_stream_end_event)
    yield f"data: {json.dumps(_stream_end_event)}\n\n"
    yield "data: [DONE]\n\n"

    logger.info(
        "[ITSM_TEMPLATE] Template response complete — wf_id=%s, elapsed_ms=%d",
        wf.id,
        _elapsed_ms,
    )


async def stream_itsm_turn2_acknowledgment(
    *,
    request: ChatCompletionRequest,
    wf: Workflow,
    tenant_id: str,
    transaction_id: str | None,
    product_caller: str | None,
    subject_token: str | None,  # noqa: ARG001 — reserved for future API calls
) -> AsyncIterator[str]:
    """Acknowledge an ITSM follow-up turn (e.g. incident number provided) and
    confirm the plan is ready, WITHOUT re-running agent matching or LLM plan
    generation.

    Emits:
    1. ``stream_start``
    2. Acknowledgment message (with incident number if found in chat)
    3. ``awaiting_review_started`` badge
    4. ``stream_end`` / ``[DONE]``

    This function is called on Turn 2+ of a template-based ITSM journey (i.e.
    when ``method_one_retrieval=True`` in the Temporal indicative context).
    """
    _tpl_start = time.time()
    _emitter = AgentActivityEmitter(workflow_id=wf.id)

    # Resolve model so stream_start is consistent with Turn 1.
    model_from_env = os.getenv("CHAT_MODEL", "auto")
    request.model = request.model or model_from_env

    # Extract the most-recently mentioned incident number from user messages.
    _inc_number: str | None = None
    for _msg in reversed(request.messages):
        if _msg.role == "user":
            _raw = _msg.content if isinstance(_msg.content, str) else ""
            _m = re.search(r"\bINC\d{5,}\b", _raw, re.IGNORECASE)
            if _m:
                _inc_number = _m.group(0).upper()
                break

    # ── 1. stream_start ───────────────────────────────────────────────
    yield f"data: {json.dumps(EventBuilder.create_stream_start_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, model=request.model, chat_id=getattr(request, 'chat_id', None)))}\n\n"

    # ── 2. Acknowledgment + ready message ─────────────────────────────
    if _inc_number:
        _ack = (
            f"Got it! I'll use incident **{_inc_number}** for your ITSM resolution.\n\n"
            "Your resolution plan is ready. Would you like to execute the plan, "
            "review it step by step, or make any amendments?"
        )
    else:
        _ack = (
            "Your ITSM resolution plan is ready. Would you like to execute the plan, "
            "review it step by step, or make any amendments?"
        )
    yield f"data: {json.dumps({'type': 'content', 'content': _ack})}\n\n"

    # ── 3. Agent activity badge ────────────────────────────────────────
    yield _emitter.awaiting_review_started()

    # ── 4. stream_end + [DONE] ─────────────────────────────────────────
    _elapsed_ms = int((time.time() - _tpl_start) * 1000)
    _stream_end_event = EventBuilder.create_stream_end_event(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        session_id=getattr(request, "session_id", None),
        product_caller=product_caller,
        is_task_complete=False,
        task_name="planning",
        task_response="awaiting_review",
        total_time_ms=_elapsed_ms,
        total_chunks=1,
        total_characters=len(_ack),
    )
    emit_control_team_event(_stream_end_event)
    yield f"data: {json.dumps(_stream_end_event)}\n\n"
    yield "data: [DONE]\n\n"

    logger.info(
        "[ITSM_TEMPLATE] Turn-2 acknowledgment complete — wf_id=%s, inc=%s, elapsed_ms=%d",
        wf.id,
        _inc_number,
        _elapsed_ms,
    )
