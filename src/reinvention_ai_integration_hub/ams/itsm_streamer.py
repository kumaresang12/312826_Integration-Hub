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


def _log_template_primary_agent(step_number: str, primary_agent: str | None, primary_score) -> None:
    if not primary_agent:
        logger.info(
            "[ITSM_TEMPLATE] Step %s → No primary agent assigned",
            step_number,
        )
        return

    if primary_score is not None:
        logger.info(
            "[ITSM_TEMPLATE] Step %s → PRIMARY: %s (score=%.2f)",
            step_number,
            primary_agent,
            primary_score,
        )
        return

    logger.info(
        "[ITSM_TEMPLATE] Step %s → PRIMARY: %s",
        step_number,
        primary_agent,
    )


def _log_template_secondary_agents(secondary_agents: list[dict]) -> None:
    for idx, secondary_agent in enumerate(secondary_agents, start=1):
        agent_id = secondary_agent.get("agentId")
        score = secondary_agent.get("score")
        if score is not None:
            logger.info(
                "[ITSM_TEMPLATE]   SECONDARY-%d: %s (score=%.2f)",
                idx,
                agent_id,
                score,
            )
            continue

        logger.info(
            "[ITSM_TEMPLATE]   SECONDARY-%d: %s",
            idx,
            agent_id,
        )


def _log_template_step_assignments(template_name: str | None, phases: list[dict]) -> None:
    """Log the deterministic step-to-agent assignments carried by a template."""
    logger.info(
        "[ITSM_TEMPLATE] Deterministic template fetched — name=%s, steps=%d",
        template_name,
        len(phases),
    )

    for step in phases:
        step_number = step.get("stepNumber", "")
        step_name = step.get("step_name", "")
        primary_agent = (step.get("primaryAgent") or {}).get("agentId")
        primary_score = step.get("primaryScore")
        secondary_agents = step.get("secondaryAgents") or []

        logger.info(
            "[ITSM_TEMPLATE] ------- Step %s: %s -------",
            step_number,
            step_name,
        )

        _log_template_primary_agent(step_number, primary_agent, primary_score)
        _log_template_secondary_agents(secondary_agents)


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
    4. Visible ``\`\`\`json`` plan block (skill-format keys matching LLM output).
    5. Incident-number ask (if no ``INC\\d{5,}`` already in chat history).
    6. Hidden ``<!-- workflow_id: `j-xxx` -->`` marker.
    7. Hidden ``<!-- EXECUTION_PAYLOAD ... -->`` marker.
    8. ``attach_plan()`` + ``set_indicative_context()`` Temporal calls.
    9. ``thinking_in_progress`` agent activity badge (draft with pending context).
    10. ``stream_end`` (``is_task_complete=True``) / ``[DONE]``.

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
    phases: list[dict] = execution_payload_raw.get("matches") or execution_payload_raw.get("phases", [])
    _log_template_step_assignments(template.get("template_name"), phases)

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
        "strategy": execution_payload_raw.get("strategy", "template-matching"),
        "model": execution_payload_raw.get("model", request.model),
        "metadata": _ep_metadata,
        "phases": phases,
    }

    # Build a matches-format copy for embedding in conversation history so
    # _extract_matching_payload() can recover it on the "approve" turn.
    _matches_payload: dict = {
        "strategy": execution_payload_raw.get("strategy", "template-matching"),
        "model": execution_payload_raw.get("model", request.model),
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

    # ── 4. Stream visible JSON plan block ─────────────────────────────
    # Transform template phases (snake_case keys) into the skill-format
    # keys that the LLM path emits so the frontend receives an identical
    # visible ```json plan block.
    _visible_steps: list[dict] = []
    for _idx, _step in enumerate(phases):
        _dep = _step.get("dependsOn", [])
        # Build Pre-Requisite: null for first step, otherwise last dependency
        if _idx == 0:
            _prereq = None
        elif _dep:
            _prereq = _dep[-1] if isinstance(_dep, list) else _dep
        else:
            _prereq = f"Step: {_idx}"
        _visible_steps.append({
            "Step No.": _step.get("stepNumber", f"Step: {_idx + 1}"),
            "Phase": _step.get("phase", ""),
            "PhaseDescription": _step.get("phase_description", ""),
            "SubPhase": _step.get("sub_phase", ""),
            "SubPhaseDescription": _step.get("sub_phase_description", ""),
            "Step Name": _step.get("step_name", ""),
            "Description": _step.get("step_description", ""),
            "Pre-Requisite": _prereq,
            "Execution_Mode": "agent",
            "Tool_Chain": [],
            "execution_constraint": "sequential",
        })
    _visible_plan_json = json.dumps(_visible_steps, indent=2)
    _visible_plan_block = f"```json\n{_visible_plan_json}\n```"
    yield f"data: {json.dumps({'type': 'content', 'content': _visible_plan_block})}\n\n"

    # ── 5. Ask for incident number if not already in chat ─────────────
    _has_inc = any(
        re.search(
            r"\bINC\d{5,}\b",
            msg.content if isinstance(msg.content, str) else "",
            re.IGNORECASE,
        )
        for msg in request.messages
        if msg.role == "user"
    )
    _ask_inc_content: str = ""
    if not _has_inc:
        _ask_form = json.dumps({
            "question": "Could you share the ServiceNow incident number you'd like to resolve?",
            "options": [],
            "freeTextLabel": "Incident number (e.g., INC0012345)",
        })
        _ask_inc_content = f"\n\n```json\n{_ask_form}\n```"
        yield f"data: {json.dumps({'type': 'content', 'content': _ask_inc_content})}\n\n"

    # ── 6. Embed hidden metadata markers ──────────────────────────────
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

    # ── 7. Attach plan to Temporal ────────────────────────────────────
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

    # ── 8. Agent activity badge ───────────────────────────────────────
    # On Turn 1 this is a DRAFT plan with a pending context question
    # (incident number).  The LLM path stays in THINKING state and emits
    # thinking_in_progress — mirror that here so the frontend sees the
    # same badge lifecycle.
    yield _emitter.thinking_in_progress()

    # ── 9. stream_end + [DONE] ────────────────────────────────────────
    _full_text = (
        _ITSM_WELCOME
        + _visible_plan_block
        + _ask_inc_content
        + _wf_id_tag
        + _ep_comment
    )
    _elapsed_ms = int((time.time() - _tpl_start) * 1000)
    _stream_end_event = EventBuilder.create_stream_end_event(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        session_id=getattr(request, "session_id", None),
        product_caller=product_caller,
        is_task_complete=True,
        task_name="conversation",
        task_response="LLM",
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
    subject_token: str | None,
) -> AsyncIterator[str]:
    """Acknowledge an ITSM follow-up turn (e.g. incident number provided) and
    confirm the plan is ready, WITHOUT re-running agent matching or LLM plan
    generation.

    Emits the same badge lifecycle as the LLM refined-plan path so the UI
    sees a seamless progression:

    1. ``thinking_started`` — "Context Gathering"
    2. ``stream_start`` event.
    3. ``thinking_completed`` — "Context Gathered"
    4. ``planning_started`` — "Designing your journey..."
    5. Acknowledgment content (incident number confirmation + plan summary).
    6. Visible ``\`\`\`json`` plan block (same skill-format as Turn 1).
    7. ``planning_completed`` — "Plan Ready" (with execution_payload).
    8. Hidden ``<!-- workflow_id -->`` + ``<!-- EXECUTION_PAYLOAD ... -->`` markers.
    9. ``awaiting_review_started`` — "Review your plan"
    10. ``stream_end`` (``is_task_complete=True``) / ``[DONE]``.

    This function is called on Turn 2+ of a template-based ITSM journey (i.e.
    when ``method_one_retrieval=True`` in the Temporal indicative context).
    """
    _tpl_start = time.time()
    _planning_svc = get_execution_service_client()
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

    # ── Fetch plan payload from Temporal ──────────────────────────────
    # Use get_journey_payload() (not get_journey_state) because attach_plan
    # stores the execution_payload in the workflow's _payload field, not in
    # the _plan field.  get_journey_state().plan returns the empty {} that
    # was passed as "plan" key during Turn 1's attach_plan call.
    _phases: list[dict] = []
    _phase_names: list[str] = []
    _ep_metadata: dict = {}
    _matches_payload: dict | None = None
    try:
        _journey_payload_resp = await _planning_svc.get_journey_payload(
            tenant_id=tenant_id,
            journey_id=wf.id,
            token=subject_token,
        )
        _payload_data: dict = _journey_payload_resp.get("payload", {})
        _phases = _payload_data.get("phases", [])
        _ep_metadata = _payload_data.get("metadata", {})
        # Deduplicate phase names preserving order
        _seen: set[str] = set()
        for _s in _phases:
            _pn = _s.get("phase", "")
            if _pn and _pn not in _seen:
                _seen.add(_pn)
                _phase_names.append(_pn)
        # Build matches-format payload for re-embedding so
        # _extract_matching_payload() works on the approve turn.
        _matches_payload = {
            "strategy": _payload_data.get("strategy", "template-matching"),
            "model": _payload_data.get("model", request.model),
            "matches": _phases,
            "metadata": _ep_metadata,
        }
    except Exception as _fetch_exc:
        logger.warning(
            "[ITSM_TEMPLATE] Failed to fetch plan payload for wf_id=%s: %s",
            wf.id,
            _fetch_exc,
        )

    # ── 1. thinking_started badge ─────────────────────────────────────
    yield _emitter.thinking_started()

    # ── 2. stream_start ───────────────────────────────────────────────
    yield f"data: {json.dumps(EventBuilder.create_stream_start_event(tenant_id=tenant_id, transaction_id=transaction_id, session_id=getattr(request, 'session_id', None), product_caller=product_caller, model=request.model, chat_id=getattr(request, 'chat_id', None)))}\n\n"

    # ── 3. thinking_completed badge ───────────────────────────────────
    yield _emitter.thinking_completed()

    # ── 4. planning_started badge ─────────────────────────────────────
    yield _emitter.planning_started()

    # ── 5. Acknowledgment + plan summary ──────────────────────────────
    _plan_summary = ""
    if _phases:
        _plan_summary = (
            f" The plan includes {len(_phases)} steps"
            f" across {len(_phase_names)} phases"
        )
        _plan_summary += "\n\n"

    if _inc_number:
        _ack = (
            f"Thank you! I have the incident number **{_inc_number}**.\n\n"
            f"Your ITSM resolution plan is ready!{_plan_summary}"
            "Would you like to review the plan step by step, "
            "execute the plan, or make any amendments?"
        )
    else:
        _ack = (
            f"Your ITSM resolution plan is ready!{_plan_summary}"
            "Would you like to review the plan step by step, "
            "execute the plan, or make any amendments?"
        )
    yield f"data: {json.dumps({'type': 'content', 'content': _ack})}\n\n"

    # ── 6. Visible JSON plan block ────────────────────────────────────
    # Re-stream the visible ```json plan block (same skill-format keys as
    # Turn 1) so the UI shows the plan details on acknowledgment.
    if _phases:
        _visible_steps: list[dict] = []
        for _idx, _step in enumerate(_phases):
            _dep = _step.get("dependsOn", [])
            if _idx == 0:
                _prereq = None
            elif _dep:
                _prereq = _dep[-1] if isinstance(_dep, list) else _dep
            else:
                _prereq = f"Step: {_idx}"
            _visible_steps.append({
                "Step No.": _step.get("stepNumber", f"Step: {_idx + 1}"),
                "Phase": _step.get("phase", ""),
                "PhaseDescription": _step.get("phase_description", ""),
                "SubPhase": _step.get("sub_phase", ""),
                "SubPhaseDescription": _step.get("sub_phase_description", ""),
                "Step Name": _step.get("step_name", ""),
                "Description": _step.get("step_description", ""),
                "Pre-Requisite": _prereq,
                "Execution_Mode": "agent",
                "Tool_Chain": [],
                "execution_constraint": "sequential",
            })
        _visible_plan_json = json.dumps(_visible_steps, indent=2)
        _visible_plan_block = f"\n\n```json\n{_visible_plan_json}\n```"
        yield f"data: {json.dumps({'type': 'content', 'content': _visible_plan_block})}\n\n"

    # ── 7. planning_completed badge (Plan Ready) ──────────────────────
    yield _emitter.planning_completed(
        total_steps=len(_phases),
        execution_payload=_matches_payload,
    )

    # ── 8. Re-embed hidden metadata markers ───────────────────────────
    # workflow_id marker — so _extract_workflow_id_from_context() resolves
    # correctly on the approve / execute turn.
    _wf_id_tag = f"\n<!-- workflow_id: `{wf.id}` -->"
    yield f"data: {json.dumps({'type': 'content', 'content': _wf_id_tag})}\n\n"

    # EXECUTION_PAYLOAD HTML comment — enables _extract_matching_payload()
    # to recover the payload on the approve turn.
    if _matches_payload:
        _ep_json = json.dumps(_matches_payload)
        _ep_comment = f"\n\n<!-- EXECUTION_PAYLOAD ```json\n{_ep_json}\n``` -->"
        yield f"data: {json.dumps({'type': 'content', 'content': _ep_comment})}\n\n"

    # ── 9. awaiting_review_started badge ───────────────────────────────
    yield _emitter.awaiting_review_started()

    # ── 10. stream_end + [DONE] ────────────────────────────────────────
    _elapsed_ms = int((time.time() - _tpl_start) * 1000)
    _stream_end_event = EventBuilder.create_stream_end_event(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        session_id=getattr(request, "session_id", None),
        product_caller=product_caller,
        is_task_complete=True,
        task_name="planning",
        task_response="awaiting_review",
        total_time_ms=_elapsed_ms,
        total_chunks=len(_phases) + 1,
        total_characters=len(_ack),
    )
    emit_control_team_event(_stream_end_event)
    yield f"data: {json.dumps(_stream_end_event)}\n\n"
    yield "data: [DONE]\n\n"

    logger.info(
        "[ITSM_TEMPLATE] Turn-2 acknowledgment complete — wf_id=%s, inc=%s, "
        "steps=%d, phases=%d, elapsed_ms=%d",
        wf.id,
        _inc_number,
        len(_phases),
        len(_phase_names),
        _elapsed_ms,
    )
