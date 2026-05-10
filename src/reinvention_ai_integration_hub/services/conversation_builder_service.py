"""
Conversation Builder Service
==============================

Handles non-deterministic conversational flows on top of the existing
journey planning pipeline. Currently supports ITSM ticket browsing:

Flow:
  1. User asks to see assigned/open tickets.
  2. LLM conversationally gathers search criteria (username, priority, state …).
  3. Service calls the ITSM orchestrator agent to search ServiceNow tickets.
  4. Presents results to user and asks which ticket to resolve.
  5. When user picks a ticket, injects the ticket context into the conversation
     and hands off to the journey builder for the deterministic ITSM journey.

Architecture note:
  This module is intentionally separate from ``journey_builder_service.py``
  to avoid overloading that file. It is imported and invoked from
  ``JourneyBuilderService.chat_completion_stream`` when a ticket-browsing
  conversational intent is detected.
"""

import json
import logging
import os
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import httpx

from core.mcp_connector import MCPConnector
from helpers.event_builder import EventBuilder
from helpers.stream_response_builder import StreamResponseBuilder
from models.chat_completion import ChatCompletionRequest, ChatMessage

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────────────────────

_ITSM_AGENT_URL = os.getenv("ITSM_AGENT_URL", "http://localhost:8082")

# Keywords that trigger ticket-browsing conversational flow.
# Instead of a brittle phrase list, we use two vocabulary sets:
# any *browse verb* + any *ticket noun* (or "my/mine" + noun) triggers the flow.
_TICKET_NOUNS: list[str] = [
    "ticket", "tickets",
    "incident", "incidents",
    "issue", "issues",
    "bug", "bugs",
    "problem", "problems",
    "case", "cases",
    "request", "requests",
    "alert", "alerts",
    "error", "errors",
    "task", "tasks",
    "item", "items",
]

_BROWSE_VERBS: list[str] = [
    "show", "list", "find", "search", "browse", "get",
    "display", "view", "fetch", "check", "pull", "look",
    "see", "give", "tell", "what", "which", "any",
]

_PERSONAL_WORDS: list[str] = [
    "my", "mine", "myself", "i have", "i own",
    "assigned to me", "in my name", "under my name",
    "of mine", "of myself", "for me", "to mine",
    "belonging to me",
    "i raised", "i created", "i opened",
    "i reported", "i submitted", "i logged",
]


def _text_has_ticket_noun(text_lower: str) -> bool:
    """Return True if text contains any ticket-like noun."""
    return any(noun in text_lower for noun in _TICKET_NOUNS)


def _is_ticket_browse_request(text_lower: str) -> bool:
    """Return True if text looks like a ticket-browsing request.

    Matches:
      - browse verb + ticket noun  ("show me tickets", "list bugs")
      - personal word + ticket noun ("my issues", "bugs of mine")
      - ticket noun + "assigned"    ("tickets assigned to me")
      - standalone patterns         ("open incidents", "pending cases")
    """
    if not _text_has_ticket_noun(text_lower):
        return False

    # Any browse verb present → match
    if any(verb in text_lower for verb in _BROWSE_VERBS):
        return True

    # Any personal reference → match
    if any(pw in text_lower for pw in _PERSONAL_WORDS):
        return True

    # Status-qualified nouns ("open tickets", "pending bugs", "assigned issues")
    _status_words = [
        "open", "pending", "assigned", "active", "unresolved",
        "new", "closed", "resolved", "critical", "high", "urgent",
    ]
    if any(sw in text_lower for sw in _status_words):
        return True

    return False

_MAX_CONTEXT_MESSAGES = 8


@dataclass
class ConversationState:
    """Tracks the state of a ticket-browsing conversation."""

    phase: str = "idle"  # idle | gathering_criteria | presenting_tickets | awaiting_selection
    search_criteria: dict[str, Any] = field(default_factory=dict)
    search_results: list[dict[str, Any]] = field(default_factory=list)
    selected_ticket: dict[str, Any] | None = None


class ConversationBuilderService:
    """Handles non-deterministic conversational flows (ticket browsing, etc.)."""

    def __init__(self):
        self._itsm_agent_url = _ITSM_AGENT_URL.rstrip("/")

    # ── Public API ────────────────────────────────────────────────────────

    @staticmethod
    def detect_ticket_browse_intent(request: ChatCompletionRequest) -> bool:
        """Check if the user's latest message is a ticket-browsing request.

        Only triggers on the *first* user message or when no journey workflow
        exists yet (detected by absence of ``<!-- workflow_id:`` markers in
        conversation history). Once a journey is in progress, ticket browsing
        is not re-triggered to avoid hijacking the planning flow.
        """
        # If there's already a workflow_id in the conversation, don't intercept
        for msg in request.messages:
            content = msg.content or ""
            if "<!-- workflow_id:" in content:
                return False

        last_user_text = _get_last_user_text(request.messages).lower()
        if not last_user_text:
            return False

        return _is_ticket_browse_request(last_user_text)

    @staticmethod
    def detect_ticket_selection_intent(
        messages: list[ChatMessage],
    ) -> str | None:
        """Check if the user selected a specific ticket to resolve.

        Returns the incident number (e.g. 'INC0012345') if found, else None.
        """
        last_user_text = _get_last_user_text(messages)
        if not last_user_text:
            return None

        text_lower = last_user_text.lower()

        # Extract incident number from text
        inc_match = re.search(r"\b(INC\d{5,})\b", last_user_text, re.IGNORECASE)
        if inc_match:
            return inc_match.group(1).upper()

        return None

    def is_in_conversation_flow(self, messages: list[ChatMessage]) -> bool:
        """Determine if we are mid-conversation in a ticket browsing flow.

        Checks conversation history for ``<!-- CONVERSATION_FLOW: ticket_browse -->``
        markers indicating the flow is active.
        """
        for msg in messages:
            content = msg.content or ""
            if "<!-- CONVERSATION_FLOW: ticket_browse" in content:
                return True
            if "<!-- CONVERSATION_FLOW: ticket_browse" in content:
                return True
        return False

    async def handle_conversation_turn(
        self,
        tenant_id: str,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
        transaction_id: str | None = None,
        product_caller: str | None = None,
        subject_token: str | None = None,
    ) -> AsyncIterator[str]:
        """Handle a single turn in the ticket-browsing conversation flow.

        This is an async generator that yields SSE event strings, just like
        ``JourneyBuilderService.chat_completion_stream``.
        """
        import time as _time
        _start = _time.time()

        response_builder = StreamResponseBuilder(
            tenant_id=tenant_id,
            transaction_id=transaction_id,
            product_caller=product_caller,
            model=request.model or os.getenv("CHAT_MODEL", "auto"),
            chat_id=request.chat_id,
        )

        # Emit stream start
        yield response_builder.build_stream_start_event()

        # Emit journey_source (LLM-driven conversation)
        yield f"data: {json.dumps({'type': 'event', 'eventName': 'journey_source', 'eventSource': 'LLM', 'model': request.model or 'auto'})}\n\n"

        last_user_text = _get_last_user_text(request.messages)

        # ── Check if user is selecting a ticket to resolve ──────────────
        if self.is_in_conversation_flow(request.messages):
            ticket_selection = self.detect_ticket_selection_intent(request.messages)
            if ticket_selection:
                    # Hand off to journey flow — yield a special event
                    handoff_content = (
                        f"Great choice! I'll now set up an ITSM resolution journey for "
                        f"**{ticket_selection}**. Let me pull up the details and create "
                        f"a plan to resolve this incident.\n\n"
                        f"<!-- CONVERSATION_HANDOFF: itsm_journey -->\n"
                        f"<!-- SELECTED_TICKET: {ticket_selection} -->"
                    )
                    yield response_builder.format_sse_event({"type": "content", "content": handoff_content})

                    # Emit a handoff event so the journey builder knows to
                    # start an ITSM journey with this ticket
                    handoff_event = {
                        "type": "event",
                        "eventName": "conversation_handoff",
                        "eventStatus": "itsm_journey",
                        "data": {
                            "incident_number": ticket_selection,
                            "source": "ticket_browse",
                        },
                    }
                    yield f"data: {json.dumps(handoff_event)}\n\n"

                    yield response_builder.build_stream_end_event()
                    yield "data: [DONE]\n\n"
                    return

        # ── Deterministic gate: personal-ticket requests MUST have a name ─
        # "my tickets", "in my name", "assigned to me" — we need the user's
        # identity before searching.  Check FIRST, before any LLM call, and
        # also try to extract a name the user may have embedded inline
        # (e.g. "show tickets assigned to beth anglin").
        is_personal = _user_implies_personal_tickets(last_user_text)
        inline_name = _extract_inline_assignee(last_user_text)

        # ── Mid-flow: user answering our username question ──────────────
        # If the conversation flow is active and the previous assistant
        # message was asking for username/display name, treat the current
        # user message as the assigned_to value and search directly.
        if self.is_in_conversation_flow(request.messages) and not is_personal:
            if _assistant_asked_for_username(request.messages):
                username = last_user_text.strip()
                if username:
                    criteria = {"assigned_to": username, "active": True}
                    async for event in self._search_and_present_tickets(
                        criteria, response_builder, tenant_config,
                    ):
                        yield event
                    yield response_builder.build_stream_end_event()
                    yield "data: [DONE]\n\n"
                    return

        if is_personal and not inline_name:
            # User wants their own tickets but didn't say who they are — ask.
            question = (
                "I'd be happy to look up your tickets! "
                "Could you share your **username** or **display name** "
                "as it appears in ServiceNow so I can find the right ones?"
            )
            content = (
                f"{question}\n\n"
                f"<!-- CONVERSATION_FLOW: ticket_browse -->"
            )
            yield response_builder.format_sse_event({"type": "content", "content": content})
            yield response_builder.build_stream_end_event()
            yield "data: [DONE]\n\n"
            return

        if is_personal and inline_name:
            # User said something like "show tickets assigned to beth anglin"
            # — we have enough to search directly, no LLM needed.
            criteria = {"assigned_to": inline_name, "active": True}
            async for event in self._search_and_present_tickets(
                criteria, response_builder, tenant_config,
            ):
                yield event
            yield response_builder.build_stream_end_event()
            yield "data: [DONE]\n\n"
            return

        # ── Fresh browse OR mid-flow answer ─────────────────────────────
        # For non-personal requests ("show all open tickets", "P1 incidents")
        # or mid-flow answers (user replying with their name after we asked),
        # use the LLM to extract criteria.
        search_criteria = await self._extract_search_criteria_via_llm(
            request, tenant_config
        )

        if search_criteria and search_criteria.get("_needs_more_info"):
            question = search_criteria.get("_question", "")
            content = (
                f"{question}\n\n"
                f"<!-- CONVERSATION_FLOW: ticket_browse -->"
            )
            yield response_builder.format_sse_event({"type": "content", "content": content})
            yield response_builder.build_stream_end_event()
            yield "data: [DONE]\n\n"
            return

        # Use extracted criteria or fall back to active tickets
        final_criteria = search_criteria if search_criteria else {"active": True}

        async for event in self._search_and_present_tickets(
            final_criteria, response_builder, tenant_config,
        ):
            yield event

        yield response_builder.build_stream_end_event()
        yield "data: [DONE]\n\n"

    # ── Private helpers ──────────────────────────────────────────────────

    async def _extract_search_criteria_via_llm(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
    ) -> dict[str, Any] | None:
        """Use LLM to extract ServiceNow search criteria from conversation.

        Returns a dict of criteria keys, or a dict with ``_needs_more_info=True``
        and ``_question`` if the LLM wants to ask the user for more details.
        """
        recent_messages = _extract_last_n_messages(request.messages)

        system_prompt = (
            "You are an ITSM assistant helping a user search ServiceNow tickets. "
            "Analyze the conversation to extract search criteria for looking up "
            "ServiceNow incidents.\n\n"
            "SUPPORTED CRITERIA:\n"
            "- assigned_to: Username or display name of the person tickets are assigned to\n"
            "- assignment_group: Team or group name\n"
            "- priority: 1=Critical, 2=High, 3=Moderate, 4=Low\n"
            "- state: new, in_progress, on_hold, resolved, closed (or comma-separated)\n"
            "- category: Incident category\n"
            "- keywords: Keywords to search in ticket descriptions\n"
            "- active: true to exclude resolved/closed tickets\n\n"
            "RULES:\n"
            "1. If the user provides enough info to search (at least one meaningful "
            "criterion like a username, group, or priority filter), return the criteria.\n"
            "2. If the user's request is vague (e.g. just 'show me tickets' with no "
            "specifics), ask ONE concise follow-up question to narrow the search. "
            "Common question: 'Whose tickets would you like to see? Please share "
            "the username or assignee name.'\n"
            "3. Do NOT ask for ServiceNow credentials or instance URL.\n"
            "4. Do NOT ask more than ONE question at a time.\n"
            "5. If the user says 'my tickets' or 'assigned to me', set assigned_to "
            "to the user's name if visible in the conversation, otherwise ask.\n\n"
            "OUTPUT FORMAT (strict JSON, no markdown fences):\n"
            "If criteria are available:\n"
            '  {"criteria": {"assigned_to": "john.doe", "active": true}}\n'
            "If more info needed:\n"
            '  {"needs_more_info": true, "question": "Your follow-up question here"}\n'
        )

        messages_for_llm = [
            {"role": "system", "content": system_prompt},
            *recent_messages,
            {
                "role": "user",
                "content": (
                    "Based on the conversation above, extract ServiceNow search "
                    "criteria or ask a follow-up question. Return JSON only."
                ),
            },
        ]

        classifier_req = ChatCompletionRequest(
            messages=[ChatMessage(**m) for m in messages_for_llm],
            temperature=0.0,
            max_tokens=300,
            stream=False,
        )

        connector = MCPConnector(
            tenant_config=tenant_config,
            include_mcp_tools=False,
        )

        try:
            resp = await connector.chat_completion(classifier_req)
            if not (resp and resp.choices):
                return None

            raw = (resp.choices[0].message.content or "").strip()
            # Strip markdown fences
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                raw = raw.rstrip("`").strip()

            parsed = json.loads(raw)

            if parsed.get("needs_more_info"):
                return {
                    "_needs_more_info": True,
                    "_question": parsed.get("question", "Could you provide more details about which tickets you'd like to see?"),
                }

            return parsed.get("criteria", {})

        except (json.JSONDecodeError, Exception) as e:
            logger.warning(
                "[CONVERSATION_BUILDER] Failed to parse LLM criteria extraction: %s", e
            )
            return None

    async def _search_tickets_via_itsm_agent(
        self, criteria: dict[str, Any]
    ) -> dict[str, Any]:
        """Call the ITSM orchestrator agent's ticket search endpoint.

        Uses the direct REST endpoint ``/api/tickets/search`` for simplicity
        (no A2A protocol overhead for this read-only lookup).
        """
        url = f"{self._itsm_agent_url}/api/tickets/search"
        logger.info(
            "[CONVERSATION_BUILDER] Searching tickets via ITSM agent: url=%s criteria=%s",
            url, criteria,
        )

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json={"criteria": criteria, "limit": 20})
            resp.raise_for_status()
            return resp.json()

    async def _search_and_present_tickets(
        self,
        criteria: dict[str, Any],
        response_builder: StreamResponseBuilder,
        tenant_config: "TenantConfig",
    ) -> AsyncIterator[str]:
        """Search tickets and yield SSE events presenting the results."""
        try:
            result = await self._search_tickets_via_itsm_agent(criteria)
        except Exception as e:
            logger.error(
                "[CONVERSATION_BUILDER] Ticket search failed: %s", e, exc_info=True
            )
            err_content = (
                "I wasn't able to search ServiceNow tickets at the moment. "
                f"Error: {e}\n\n"
                "Please check that the ITSM orchestrator agent is running and "
                "the ServiceNow connection is configured."
            )
            yield response_builder.format_sse_event({"type": "content", "content": err_content})
            return

        incidents = result.get("incidents", [])
        count = result.get("count", 0)

        if count == 0:
            no_results = (
                "No incidents found matching your criteria. "
                "Would you like to try different search criteria?\n\n"
                "You can search by:\n"
                "- **Username** (assigned to)\n"
                "- **Priority** (Critical, High, Moderate, Low)\n"
                "- **State** (New, In Progress, On Hold)\n"
                "- **Keywords** in ticket description\n\n"
                "<!-- CONVERSATION_FLOW: ticket_browse -->"
            )
            yield response_builder.format_sse_event({"type": "content", "content": no_results})
            return

        # Format ticket list for display
        lines = [f"I found **{count}** incident(s) matching your search:\n\n"]
        lines.append("| # | Incident | Priority | State | Description | Assigned To |")
        lines.append("|---|----------|----------|-------|-------------|-------------|")

        for idx, inc in enumerate(incidents[:20], start=1):
            number = inc.get("number", "?")
            priority = inc.get("priority", "?")
            state = inc.get("state", "?")
            short_desc = (inc.get("short_description", "No description") or "")[:60]
            assigned = inc.get("assigned_to", "Unassigned") or "Unassigned"
            lines.append(
                f"| {idx} | **{number}** | {priority} | {state} | {short_desc} | {assigned} |"
            )

        lines.append("")
        lines.append(
            "Would you like to **resolve** any of these tickets? "
            "Just tell me the incident number (e.g. *resolve INC0012345*)."
        )

        # Embed a hidden marker so the conversation flow stays active
        lines.append(f"\n<!-- CONVERSATION_FLOW: ticket_browse -->")

        content = "\n".join(lines)
        yield response_builder.format_sse_event({"type": "content", "content": content})

        # Emit a structured event with the ticket data
        tickets_event = {
            "type": "event",
            "eventName": "ticket_search_results",
            "data": {
                "count": count,
                "criteria": criteria,
                "incidents": [
                    {
                        "number": inc.get("number", ""),
                        "priority": inc.get("priority", ""),
                        "state": inc.get("state", ""),
                        "short_description": inc.get("short_description", ""),
                        "assigned_to": inc.get("assigned_to", ""),
                        "category": inc.get("category", ""),
                    }
                    for inc in incidents[:20]
                ],
            },
        }
        yield f"data: {json.dumps(tickets_event)}\n\n"

    @staticmethod
    def detect_handoff_in_history(
        messages: list[ChatMessage],
    ) -> str | None:
        """Check if a conversation handoff marker exists and return the incident number.

        Used by ``journey_builder_service.py`` to detect that the conversation
        builder has handed off to the ITSM journey flow. Returns the selected
        incident number so the journey can be pre-seeded with ticket context.
        """
        for msg in reversed(messages):
            content = msg.content or ""
            match = re.search(
                r"<!-- SELECTED_TICKET:\s*(INC\d{5,})\s*-->",
                content,
                re.IGNORECASE,
            )
            if match:
                return match.group(1).upper()
        return None


# ── Module-level helpers ─────────────────────────────────────────────────────

def _get_last_user_text(messages: list[ChatMessage]) -> str:
    """Return the text content of the last user message."""
    for msg in reversed(messages):
        if msg.role == "user" and msg.content:
            if isinstance(msg.content, str):
                return msg.content.strip()
            if isinstance(msg.content, list):
                return " ".join(
                    block.get("text", "")
                    for block in msg.content
                    if isinstance(block, dict) and block.get("type") == "text"
                ).strip()
    return ""


def _user_implies_personal_tickets(text: str) -> bool:
    """Return True when the user's message implies they want their OWN tickets.

    Uses two checks:
      1. Direct personal phrases ("my tickets", "assigned to me")
      2. Any ticket noun + personal word ("bugs of mine", "issues assigned to me")
    """
    text_lower = text.lower()

    # Direct personal phrases (don't need a ticket noun nearby)
    _direct_personal = [
        "assigned to me", "in my name", "under my name",
        "belonging to me", "of mine", "of myself", "to mine",
        "i raised", "i created", "i opened",
        "i reported", "i submitted", "i logged",
        "i'm working on", "im working on",
        "show me mine", "show mine", "list mine", "get mine",
    ]
    if any(p in text_lower for p in _direct_personal):
        return True

    # "my" + ticket noun ("my tickets", "my bugs", "my issues", "my cases")
    if _text_has_ticket_noun(text_lower) and re.search(r"\bmy\b", text_lower):
        return True

    # "for me" only with ticket noun context
    if "for me" in text_lower and _text_has_ticket_noun(text_lower):
        return True

    return False


def _extract_inline_assignee(text: str) -> str | None:
    """Extract an assignee name embedded in the user's message.

    Handles patterns like:
      - "show tickets assigned to beth anglin"
      - "tickets for john.doe"
      - "issues for admin"
      - "bugs assigned to fred luddy"

    Returns the extracted name/username, or None if not found.
    """
    _self_refs = {"me", "my", "mine", "myself", "us", "our", "the team", "i"}
    patterns = [
        r"assigned\s+to\s+(.+?)(?:\s*$|\s*[,.])",
        r"(?:tickets?|incidents?|issues?|bugs?|problems?|cases?|requests?|items?|tasks?|alerts?|errors?)\s+(?:for|of|by)\s+(.+?)(?:\s*$|\s*[,.])",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            # Use the last captured group (different patterns have the name in different groups)
            name = m.group(m.lastindex).strip()
            if name.lower() not in _self_refs:
                return name
    return None


def _assistant_asked_for_username(messages: list) -> bool:
    """Return True if the last assistant message was asking for the user's name/username.

    This detects the follow-up turn where the user is answering our
    "Could you share your username?" question.
    """
    for msg in reversed(messages):
        if msg.role == "assistant" and msg.content:
            content = msg.content if isinstance(msg.content, str) else ""
            content_lower = content.lower()
            if "<!-- conversation_flow: ticket_browse -->" in content_lower and any(
                phrase in content_lower
                for phrase in ("username", "display name", "your name", "who you are")
            ):
                return True
            return False
        if msg.role == "user":
            continue
    return False


def _extract_last_n_messages(
    messages: list[ChatMessage], n: int = _MAX_CONTEXT_MESSAGES
) -> list[dict]:
    """Return the last *n* messages as a list of {role, content} dicts."""
    recent = messages[-n:] if len(messages) > n else messages
    return [
        {"role": m.role, "content": (m.content or "")[:600]}
        for m in recent
        if m.content
    ]


# ── Singleton accessor ──────────────────────────────────────────────────────

_conversation_builder_instance: ConversationBuilderService | None = None


def get_conversation_builder_service() -> ConversationBuilderService:
    """Return the singleton ConversationBuilderService instance."""
    global _conversation_builder_instance
    if _conversation_builder_instance is None:
        _conversation_builder_instance = ConversationBuilderService()
    return _conversation_builder_instance
