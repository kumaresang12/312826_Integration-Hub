"""Scope Router — dynamic scoping loop before workflow creation.

Owns the pre-workflow classification conversation: asks the user ONE MCQ
question per turn (via the LLM with [SCOPING MODE] preamble injected) until
it can confidently classify the request into one of:

  S0 GENERAL      — still ambiguous, loop continues
  S1 OUT_OF_DOMAIN — definitively outside platform scope, session terminates
  S2 M1           — enterprise transformation → hand off to M1 path
  S3 GWP          — code build/migrate/enhance → hand off to GWP path

The router has NO knowledge of workflows, agents, EM retrieval, or entitlements.
It only drives the scoping conversation and parses the LLM's scope decision JSON.
Entitlement checks remain in JourneyBuilderService where they are today.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from helpers.stream_response_builder import StreamResponseBuilder
from models.chat_completion import ChatCompletionRequest, ChatMessage
from services.scoping_session import ScopeBucket, ScopingSession

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# [SCOPING MODE] preamble — injected as the LAST system message so the LLM
# reads it as the most recent instruction, overriding the default plan-first
# behaviour in ump_journey_builder.md.
# ---------------------------------------------------------------------------

_SCOPING_PREAMBLE = """\
[SCOPING MODE — READ THIS BEFORE DOING ANYTHING ELSE]

You are currently in SCOPING MODE. Your ONLY job right now is to determine
what kind of request the user has, so the backend can route it to the right
specialist pipeline. Do NOT generate a journey plan yet. Do NOT call any tools.

WHAT YOU KNOW SO FAR:
The user has started a conversation. Read everything they have said so far,
including any uploaded document, and determine which bucket applies.

THE FOUR BUCKETS:

  S0 GENERAL — Greeting, "good morning", pure pleasantries, or the intent is
               completely ambiguous. No classifiable topic yet.

  S1 OUT_OF_DOMAIN — The user's request is substantive but definitively outside
                     this platform's scope (cooking, health, personal finance,
                     travel, entertainment, general trivia, etc.).

  S2 M1 — Enterprise transformation, modernisation, or reinvention:
          cloud migration, mainframe modernisation, ERP (SAP/Oracle/Dynamics),
          managed services, cybersecurity, digital strategy, operating model,
          data platform, go-to-market, proposal creation.

  S3 GWP — Concrete software engineering task on a specific codebase:
           migrating code to a new language/framework, building a new application
           from scratch (greenfield), adding features or refactoring an existing
           codebase, containerisation, CI/CD, API or database schema development.

YOUR BEHAVIOUR EACH TURN:

Case A — You are CONFIDENT of S2 or S3:
  Write ONE sentence summarising what you understand the user wants to do, then
  invite them to confirm or add any extra context. Keep the phrasing neutral —
  do NOT promise to start or imply you have already begun. For example:
    "Got it — it sounds like you want to [brief restatement of intent]. Feel free
    to confirm or share any additional details."
  Then, on the NEXT line, emit the scope decision JSON block EXACTLY as shown
  below, then STOP. Do not generate a plan. Do not ask more questions.

Case B — You are CONFIDENT this is S1 (out of domain):
  Politely decline in 1-2 sentences. Then emit the JSON block with S1. STOP.

Case C — You are NOT YET CONFIDENT (S0 still applies, or ambiguous between S2/S3):
  Ask ONE clarifying question using the MCQ format (JSON fenced block with
  "question", "options", and "freeTextLabel"). Reference what the user has
  already said. Do NOT emit a scope_decision JSON. STOP after the question.

  The question must be smart and specific — derived from what the user has
  told you so far, including any attached document. Never ask something the
  user has already answered.

SCOPE DECISION JSON FORMAT (Case A and B only):
Output this as a fenced json block — it is parsed by the backend and NOT shown to the user.

```json
{
  "scope_decision": "S2",
  "routing_reason": "User explicitly asked for a cloud migration strategy for their mainframe"
}
```

Valid values for scope_decision: "S1", "S2", "S3"
Do NOT include scope_decision "S0" — that means you are not ready to decide.

IMPORTANT RULES:
- ONE question OR one decision per turn. Never both.
- Never ask about the client name — that is already known from the engagement context.
- Never generate a journey plan in this mode.
- If the user provides all the context you need in their first message, emit
  the scope decision immediately without asking any questions.
- For S3, note the sub-type in routing_reason: "migration", "greenfield", or "enhancement".

[END SCOPING MODE]
"""

# Pattern to extract the scope decision JSON from LLM response content.
# The block may be fenced with ```json ... ``` or appear inline.
_DECISION_JSON_PATTERN = re.compile(
    r"```\s*json\s*\n?\s*(\{[^`]*\"scope_decision\"\s*:[^`]*\})\s*```",
    re.IGNORECASE | re.DOTALL,
)

# Looser fallback: bare JSON object containing scope_decision
_DECISION_JSON_FALLBACK = re.compile(
    r'\{\s*"scope_decision"\s*:\s*"(S[0-3])"[^}]*\}',
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Decision parsing
# ---------------------------------------------------------------------------

def extract_scope_decision(content: str) -> dict | None:
    """Parse the scope decision JSON from LLM response content.

    Returns a dict with keys 'scope_decision' and 'routing_reason', or None
    if no decision block is present (meaning the LLM asked a question instead).
    Logs the result but does NOT alter the content string — stripping is done
    by the caller before yielding to the user.
    """
    match = _DECISION_JSON_PATTERN.search(content)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if "scope_decision" in parsed:
                logger.info(
                    "[SCOPE_ROUTER] Decision JSON parsed: scope=%s reason=%s",
                    parsed.get("scope_decision"),
                    str(parsed.get("routing_reason", ""))[:120],
                )
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback: bare JSON without fences
    fb = _DECISION_JSON_FALLBACK.search(content)
    if fb:
        scope_val = fb.group(1).upper()
        logger.info("[SCOPE_ROUTER] Decision via fallback pattern: scope=%s", scope_val)
        return {"scope_decision": scope_val, "routing_reason": ""}

    return None


def strip_scope_decision_json(content: str) -> str:
    """Remove the scope decision JSON block from content before showing to the user."""
    content = _DECISION_JSON_PATTERN.sub("", content)
    content = _DECISION_JSON_FALLBACK.sub("", content)
    return content.strip()


# ---------------------------------------------------------------------------
# Preamble injection
# ---------------------------------------------------------------------------

def _build_scoping_request(
    request: ChatCompletionRequest,
    session: ScopingSession,
) -> ChatCompletionRequest:
    """Build a shallow copy of the request with [SCOPING MODE] preamble injected.

    The copy shares the messages list reference but with an additional system
    message appended (not mutating the original list). The full ump_journey_builder
    skill is already present in an earlier system message (injected by
    DocumentProcessor.inject_passthrough_prompt before this call in JBS).
    We append the preamble as the LAST system message so the LLM prioritises it.

    If Q&A has been accumulated from prior scoping turns, it is prepended to
    the preamble so the LLM knows what has already been asked.
    """
    req_copy = request.model_copy(deep=False)
    req_copy.messages = list(request.messages)  # shallow copy of list

    prior_qa = ""
    if session.qa_turns:
        lines = ["Prior scoping Q&A already answered — do NOT re-ask these:"]
        for i, (q, a) in enumerate(session.qa_turns, 1):
            lines.append(f"  Q{i}: {q}")
            lines.append(f"  A{i}: {a}")
        prior_qa = "\n".join(lines) + "\n\n"

    preamble_content = prior_qa + _SCOPING_PREAMBLE
    req_copy.messages.append(ChatMessage(role="system", content=preamble_content))

    # MCP tools must be disabled during scoping — we are not generating a plan.
    req_copy.stream = True
    return req_copy


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

async def run_scoping_turn(
    session: ScopingSession,
    request: ChatCompletionRequest,
    tenant_config: "TenantConfig",
    transaction_id: str | None = None,
    product_caller: str | None = None,
) -> AsyncIterator[str]:
    """Run one turn of the scoping loop.

    YIELDS NOTHING when the LLM makes a scope decision (S1/S2/S3) on this turn.
    The caller detects the updated session.bucket and falls through to workflow
    creation and M1/GWP planning in the SAME HTTP request — no extra round-trip.

    YIELDS a complete SSE stream (stream_start → question → stream_end → [DONE])
    only when the LLM is still not confident (S0) and asks a clarifying question.
    In that case the caller should `return` and wait for the next user message.

    Side effects on session:
    - session.bucket updated to S1/S2/S3 if LLM emitted a scope_decision JSON.
    - Q&A recorded: last user message stored as the answer to the previous turn's
      assistant question.
    """
    from core.mcp_connector import MCPConnector  # local import — avoids circular

    # Record the user's answer from the previous scoping turn into the session.
    _last_user = ""
    _last_assistant_q = ""
    for msg in reversed(request.messages):
        if msg.role == "user" and not _last_user:
            _last_user = (msg.content if isinstance(msg.content, str) else "") or ""
        elif msg.role == "assistant" and not _last_assistant_q:
            _last_assistant_q = (msg.content if isinstance(msg.content, str) else "") or ""
        if _last_user and _last_assistant_q:
            break

    if _last_user and _last_assistant_q and session.qa_turns is not None:
        if not session.qa_turns or session.qa_turns[-1][1] != _last_user:
            _q_text = _extract_question_text(_last_assistant_q)
            if _q_text:
                session.add_qa(_q_text, _last_user)
                logger.info(
                    "[SCOPE_ROUTER] Recorded Q&A turn %d for session %s",
                    len(session.qa_turns), session.conv_key,
                )

    # Build scoping request with [SCOPING MODE] preamble injected.
    # The ump_journey_builder skill was already injected by JBS before this call.
    scoping_req = _build_scoping_request(request, session)

    connector = MCPConnector(
        tenant_config=tenant_config,
        transaction_id=transaction_id,
        product_caller=product_caller,
        include_mcp_tools=False,
    )

    _response_builder = StreamResponseBuilder(
        tenant_id=session.tenant_id,
        transaction_id=transaction_id,
        product_caller=product_caller,
        model=request.model or "",
        chat_id=getattr(request, "chat_id", None),
        enable_journey_context_tracking=False,
        conversation_messages=list(request.messages),
    )

    # Consume ALL LiteLLM chunks first. We buffer here regardless of outcome so
    # we can parse the decision JSON before deciding whether to stream anything.
    async for raw_chunk in connector.chat_completion_stream(scoping_req):
        if not raw_chunk or raw_chunk.strip() == "" or raw_chunk.strip() == "data: [DONE]":
            continue
        if not raw_chunk.startswith("data: "):
            continue
        data_str = raw_chunk[6:].strip()
        if data_str == "[DONE]":
            continue
        try:
            data = json.loads(data_str)
        except json.JSONDecodeError:
            continue
        formatted = _response_builder.format_for_client(data)
        if formatted:
            _response_builder.buffer_content_event(formatted)

    _response_builder.flush_content_buffer()
    _full_content = _response_builder.get_full_content()

    # Parse the scope decision from the full buffered response.
    _decision = extract_scope_decision(_full_content)
    if _decision:
        _apply_decision(session, _decision)
        logger.info(
            "[SCOPE_ROUTER] Decision made this turn (%s) — passing control to planner",
            _decision.get("scope_decision"),
        )
        _clean_content = strip_scope_decision_json(_full_content).strip()
        if session.bucket == ScopeBucket.S1:
            # S1 (out of domain): stream the LLM's polite decline.
            # No plan follows, so we emit a full SSE stream including [DONE].
            if _clean_content:
                yield _response_builder.build_stream_start_event()
                yield StreamResponseBuilder.format_sse_event(
                    {"type": "content", "content": _clean_content}
                )
                yield _response_builder.build_stream_end_event()
                yield "data: [DONE]\n\n"
        else:
            # S2/S3: stream whatever the LLM wrote before the JSON decision
            # (typically a brief confirmation like "Great — let me build that plan.").
            # The caller (JBS) decides whether to fall through to the planner
            # immediately or wait for a user confirmation turn, based on whether
            # the session was already S2 before this call.
            # We do NOT emit [DONE] here — JBS controls the stream lifecycle.
            if _clean_content:
                yield _response_builder.build_stream_start_event()
                yield StreamResponseBuilder.format_sse_event(
                    {"type": "content", "content": _clean_content}
                )
                yield _response_builder.build_stream_end_event()
                # NOTE: do NOT yield "data: [DONE]\n\n" here — JBS owns the stream
                # end for S2/S3 turns. Emitting [DONE] here would close the
                # extension's SSE listener before the intent-classifier events
                # (e.g. codebase_location_request) are delivered.
        return

    # No decision — the LLM asked a clarifying question. Stream it to the user
    # and signal the caller to wait for the next message (return early in JBS).
    logger.info(
        "[SCOPE_ROUTER] No decision this turn — session %s stays S0, streaming question",
        session.conv_key,
    )
    _clean_content = strip_scope_decision_json(_full_content).strip()

    yield _response_builder.build_stream_start_event()
    if _clean_content:
        yield StreamResponseBuilder.format_sse_event(
            {"type": "content", "content": _clean_content}
        )
    yield _response_builder.build_stream_end_event()
    yield "data: [DONE]\n\n"


def _apply_decision(session: ScopingSession, decision: dict) -> None:
    """Apply a parsed scope decision to the session. Does NOT lock — caller does that."""
    raw = (decision.get("scope_decision") or "").upper().strip()
    reason = decision.get("routing_reason", "")

    if raw == "S1":
        session.mark_out_of_domain(routing_reason=reason)
    elif raw == "S2":
        session.bucket = ScopeBucket.S2
        session.routing_reason = reason
        logger.info("[SCOPE_ROUTER] Session %s → S2 M1 pending entitlement check", session.conv_key)
    elif raw == "S3":
        session.bucket = ScopeBucket.S3
        session.routing_reason = reason
        logger.info("[SCOPE_ROUTER] Session %s → S3 GWP pending entitlement check", session.conv_key)
    else:
        logger.warning(
            "[SCOPE_ROUTER] Unrecognised scope_decision value '%s' — ignoring", raw
        )


def _extract_question_text(assistant_content: str) -> str:
    """Extract the human-readable question from an assistant message.

    If the message contains a JSON MCQ block, extract the 'question' field.
    Otherwise return the full content stripped of JSON fences.
    """
    for raw in re.findall(r"```\s*json\s*\n?([\s\S]*?)```", assistant_content, re.IGNORECASE):
        raw = raw.strip()
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and "question" in parsed:
                return parsed["question"]
        except json.JSONDecodeError:
            continue
    # Fallback: strip JSON fences and return plain text (capped)
    plain = re.sub(r"```[\s\S]*?```", "", assistant_content).strip()
    return plain[:300] if plain else ""
