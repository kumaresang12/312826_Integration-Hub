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
#TODO Temporary hooked ITSM Agent URL for canvas integration. The implementation that we need to register pinkfish and sericenow MCP and zero code change we can search tickets. Due to waiting for enterprise edition of servicenow keeping PDE .So its temporary
_ITSM_AGENT_URL = os.getenv("ITSM_AGENT_URL")
_CLASSIFIER_MODEL = os.getenv("CLASSIFIER_MODEL") or os.getenv("CHAT_MODEL", "auto")
_MAX_CONTEXT_MESSAGES = 8

# ── Intent classification prompt ─────────────────────────────────────────────

_INTENT_CLASSIFIER_PROMPT = """\
You are an ITSM intent classifier. Analyze the user's latest message and classify it into exactly ONE intent.

INTENTS:
1. "ticket_browse" — The user wants to LIST, SEARCH, VIEW, or BROWSE tickets/incidents/issues/bugs/problems/cases/alerts/errors/requests/tasks. Examples: "show my tickets", "list all bugs", "what issues are open", "find incidents assigned to john", "any P1 alerts?"
2. "ticket_browse_personal" — Same as ticket_browse BUT the user specifically wants THEIR OWN items (uses words like "my", "mine", "myself", "assigned to me", "in my name", "i raised", "i created", "i opened", etc.) WITHOUT specifying a concrete username/display name.
3. "ticket_browse_personal_named" — Same as ticket_browse_personal BUT the user also provided a specific name. Extract the name. Examples: "show tickets assigned to Beth Anglin", "list bugs for john.doe"
4. "ticket_resolve" — The user wants to RESOLVE, FIX, ADDRESS, INVESTIGATE, REMEDIATE, HANDLE, or WORK ON a specific incident. Must reference a specific ticket number (e.g. INC0012345). Examples: "resolve INC0010001", "fix INC0012345", "let's investigate INC0099999"
5. "ticket_status" — The user wants to CHECK STATUS, VIEW DETAILS, or GET INFO about a specific incident WITHOUT resolving it. Must reference a specific ticket number. Examples: "status of INC0010001", "what's the status of INC0012345", "details of INC0099999", "show INC0010001", "INC0010001 status", "tell me about INC0010001"
6. "other" — Anything else: general questions, greetings, non-ticket queries, etc. Examples: "what is ServiceNow?", "hello", "thanks", "how do I reset my password?"

RULES:
- Return ONLY valid JSON, no markdown fences, no explanation text.
- For "ticket_browse_personal_named", extract the name into "assignee" field.
- For "ticket_resolve", extract the incident number into "incident_number" field.
- For "ticket_status", extract the incident number into "incident_number" field.
- If uncertain between ticket_browse and other, lean toward "other" to avoid false positives.
- IMPORTANT: "status of INC..." or "details of INC..." is ALWAYS "ticket_status", NEVER "ticket_resolve".
- IMPORTANT: Consider the FULL conversation context. If the assistant previously asked for a username/name and the user responds with a name, classify as "ticket_browse_personal_named" (extract the name into "assignee").
- If the user provides a single word or name after the assistant asked for a username, that IS a ticket_browse_personal_named intent.
- If the user says something like "Critical", "High priority", "P1", "open tickets", "new tickets" in the context of browsing tickets, classify as "ticket_browse" (the search criteria will be extracted separately).

OUTPUT FORMAT:
{"intent": "ticket_browse", "confidence": 0.95}
{"intent": "ticket_browse_personal", "confidence": 0.9}
{"intent": "ticket_browse_personal_named", "confidence": 0.92, "assignee": "Beth Anglin"}
{"intent": "ticket_resolve", "confidence": 0.95, "incident_number": "INC0010001"}
{"intent": "ticket_status", "confidence": 0.95, "incident_number": "INC0010001"}
{"intent": "other", "confidence": 0.85}
"""


# ── Module-level helpers (defined before class so Pylance sees them) ─────────

def _get_last_user_text(messages: list) -> str:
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


def _assistant_asked_for_username(messages: list) -> bool:
    """Return True if the last assistant message was explicitly asking for the user's name/username.

    Only matches when the assistant asked a direct question about the user's
    identity — NOT when "username" appears incidentally in a list or table.
    """
    for msg in reversed(messages):
        if msg.role == "assistant" and msg.content:
            content = msg.content if isinstance(msg.content, str) else ""
            content_lower = content.lower()
            if "<!-- conversation_flow: ticket_browse -->" not in content_lower:
                return False
            # Must contain a direct question asking for the username
            _asking_patterns = [
                "share your username",
                "share your display name",
                "what is your username",
                "what's your username",
                "provide your username",
                "provide your name",
                "could you share your",
                "what is your name",
                "who are you",
            ]
            return any(p in content_lower for p in _asking_patterns)
        if msg.role == "user":
            continue
    return False


# Patterns to strip from a username answer to extract just the name
_NAME_STRIP_PATTERNS = re.compile(
    r"^(?:my\s+)?(?:username|name|display\s*name)\s+(?:is|:)\s*",
    re.IGNORECASE,
)


def _extract_name_from_answer(text: str) -> str:
    """Extract a clean name from user's answer to the username question.

    Handles patterns like:
      "Username is Mathew Taylor" → "Mathew Taylor"
      "My name is John Doe" → "John Doe"
      "Mathew Taylor" → "Mathew Taylor"
      "it's Beth Anglin" → "Beth Anglin"
    """
    cleaned = text.strip()
    cleaned = _NAME_STRIP_PATTERNS.sub("", cleaned).strip()
    cleaned = re.sub(r"^(?:it'?s|that'?s)\s+", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = cleaned.rstrip(".,;!?")
    return cleaned


def _extract_last_n_messages(
    messages: list, n: int = _MAX_CONTEXT_MESSAGES
) -> list[dict]:
    """Return the last *n* messages as a list of {role, content} dicts."""
    recent = messages[-n:] if len(messages) > n else messages
    return [
        {"role": m.role, "content": (m.content or "")[:600]}
        for m in recent
        if m.content
    ]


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
        self._itsm_agent_url = (_ITSM_AGENT_URL or "").rstrip("/")

    # ── Public API ────────────────────────────────────────────────────────

    async def classify_user_intent(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
    ) -> dict[str, Any]:
        """Classify the user's latest message intent using the LLM.

        Returns a dict with at minimum ``{"intent": "<type>"}`` where type is
        one of: ``ticket_browse``, ``ticket_browse_personal``,
        ``ticket_browse_personal_named``, ``ticket_resolve``, ``other``.

        Additional fields depending on intent:
        - ``assignee``: for ``ticket_browse_personal_named``
        - ``incident_number``: for ``ticket_resolve``
        """
        last_user_text = _get_last_user_text(request.messages)
        if not last_user_text:
            return {"intent": "other", "confidence": 1.0}

        # Include recent conversation context so the LLM understands follow-ups
        # (e.g. user answering "Mathew Taylor" after bot asked "What's your username?")
        recent_context = _extract_last_n_messages(request.messages, n=6)

        messages_for_llm = [
            {"role": "system", "content": _INTENT_CLASSIFIER_PROMPT},
            *recent_context,
        ]
        # Ensure the last message is from the user
        if messages_for_llm[-1].get("role") != "user":
            messages_for_llm.append({"role": "user", "content": last_user_text})

        classifier_req = ChatCompletionRequest(
            messages=[ChatMessage(**m) for m in messages_for_llm],
            model=_CLASSIFIER_MODEL,
            temperature=0.0,
            max_tokens=150,
            stream=False,
        )

        connector = MCPConnector(
            tenant_config=tenant_config,
            include_mcp_tools=False,
        )

        try:
            resp = await connector.chat_completion(classifier_req)
            if not (resp and resp.choices):
                logger.warning("[CONVERSATION_BUILDER] Intent classification returned empty response")
                return {"intent": "other", "confidence": 0.0}

            raw = (resp.choices[0].message.content or "").strip()
            # Strip markdown fences and any trailing commentary
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                # Take only the content before the closing fence
                fence_pos = raw.find("```")
                if fence_pos != -1:
                    raw = raw[:fence_pos].strip()
                else:
                    raw = raw.rstrip("`").strip()

            # Extract the first JSON object even if LLM appended commentary
            json_match = re.search(r"\{[^}]+\}", raw)
            if json_match:
                raw = json_match.group(0)

            parsed = json.loads(raw)
            intent = parsed.get("intent", "other")

            # Validate intent value
            valid_intents = {
                "ticket_browse", "ticket_browse_personal",
                "ticket_browse_personal_named", "ticket_resolve",
                "ticket_status", "other",
            }
            if intent not in valid_intents:
                logger.warning("[CONVERSATION_BUILDER] LLM returned unknown intent: %s", intent)
                return {"intent": "other", "confidence": 0.0}

            logger.info(
                "[CONVERSATION_BUILDER] Intent classified via %s: %s (confidence=%.2f)",
                _CLASSIFIER_MODEL, intent, parsed.get("confidence", 0.0),
            )
            return parsed

        except (json.JSONDecodeError, Exception) as e:
            logger.warning("[CONVERSATION_BUILDER] Intent classification failed: %s", e)
            # Regex fallback so obvious patterns still route when the LLM is unreachable
            fallback = self._regex_fallback_intent(last_user_text)
            if fallback:
                logger.info(
                    "[CONVERSATION_BUILDER] Using regex fallback intent: %s",
                    fallback.get("intent"),
                )
                return fallback
            return {"intent": "other", "confidence": 0.0}

    # ── Regex patterns for fallback when LLM classifier is unavailable ────
    _RE_TICKET_STATUS = re.compile(
        r"(?:status|detail|info)\b.*\b(INC\d{5,})", re.IGNORECASE,
    )
    _RE_TICKET_STATUS_REV = re.compile(
        r"\b(INC\d{5,})\b.*\b(?:status|detail|info)", re.IGNORECASE,
    )
    _RE_TICKET_RESOLVE = re.compile(
        r"(?:resolve|fix|remediate|investigate)\b.*\b(INC\d{5,})", re.IGNORECASE,
    )
    _RE_TICKET_BROWSE = re.compile(
        r"\b(?:show|list|view|browse|find|get|display|search)\b.*\b(?:ticket|incident|issue|bug)",
        re.IGNORECASE,
    )

    @staticmethod
    def _regex_fallback_intent(text: str) -> dict[str, Any] | None:
        """Lightweight regex fallback for when the LLM classifier is unavailable."""
        m = (
            ConversationBuilderService._RE_TICKET_STATUS.search(text)
            or ConversationBuilderService._RE_TICKET_STATUS_REV.search(text)
        )
        if m:
            return {"intent": "ticket_status", "confidence": 0.7, "incident_number": m.group(1).upper()}

        m = ConversationBuilderService._RE_TICKET_RESOLVE.search(text)
        if m:
            return {"intent": "ticket_resolve", "confidence": 0.7, "incident_number": m.group(1).upper()}

        if ConversationBuilderService._RE_TICKET_BROWSE.search(text):
            return {"intent": "ticket_browse", "confidence": 0.6}

        return None

    @staticmethod
    def is_ticket_related_intent(intent_result: dict[str, Any]) -> bool:
        """Return True if the classified intent is any ticket-related flow."""
        return intent_result.get("intent", "other").startswith("ticket_")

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
        intent_result: dict[str, Any] | None = None,
        transaction_id: str | None = None,
        product_caller: str | None = None,
        subject_token: str | None = None,
    ) -> AsyncIterator[str]:
        """Handle a single turn in the ticket-browsing conversation flow.

        Args:
            intent_result: Pre-classified intent from ``classify_user_intent``.
                           If None, the method classifies internally.

        This is an async generator that yields SSE event strings.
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
        yield f"data: {json.dumps({'type': 'event', 'eventName': 'journey_source', 'eventSource': 'LLM', 'flow_name': 'itsm_engineering', 'model': request.model or 'auto'})}\n\n"

        last_user_text = _get_last_user_text(request.messages)

        # Classify intent if not provided
        if intent_result is None:
            intent_result = await self.classify_user_intent(request, tenant_config)

        intent = intent_result.get("intent", "other")

        # ── ticket_resolve — hand off to ITSM journey ───────────────────
        if intent == "ticket_resolve":
            ticket_number = intent_result.get("incident_number", "")
            if ticket_number:
                handoff_content = (
                    f"Great choice! I'll now set up an ITSM resolution journey for "
                    f"**{ticket_number}**. Let me pull up the details and create "
                    f"a plan to resolve this incident.\n\n"
                    f"<!-- CONVERSATION_HANDOFF: itsm_journey -->\n"
                    f"<!-- SELECTED_TICKET: {ticket_number} -->"
                )
                yield response_builder.format_sse_event({"type": "content", "content": handoff_content})

                handoff_event = {
                    "type": "event",
                    "eventName": "conversation_handoff",
                    "eventStatus": "itsm_journey",
                    "data": {
                        "incident_number": ticket_number,
                        "source": "ticket_browse",
                    },
                }
                yield f"data: {json.dumps(handoff_event)}\n\n"

                yield response_builder.build_stream_end_event()
                yield "data: [DONE]\n\n"
                return

        # ── ticket_status — show ticket details without starting a journey
        if intent == "ticket_status":
            ticket_number = intent_result.get("incident_number", "")
            if ticket_number:
                async for event in self._fetch_and_present_ticket_status(
                    ticket_number, response_builder, tenant_config,
                ):
                    yield event
                yield response_builder.build_stream_end_event()
                yield "data: [DONE]\n\n"
                return

        # ── ticket_browse_personal — user wants their own tickets, ask name
        if intent == "ticket_browse_personal":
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

        # ── ticket_browse_personal_named — search by extracted assignee ──
        if intent == "ticket_browse_personal_named":
            assignee = intent_result.get("assignee", "")
            if assignee:
                criteria = {"assigned_to": assignee, "active": True}
                async for event in self._search_and_present_tickets(
                    criteria, response_builder, tenant_config,
                ):
                    yield event
                yield response_builder.build_stream_end_event()
                yield "data: [DONE]\n\n"
                return

        # ── Mid-flow: user answering our username question ──────────────
        if self.is_in_conversation_flow(request.messages):
            if _assistant_asked_for_username(request.messages):
                # Extract just the name from user text like "Username is Mathew Taylor"
                username = _extract_name_from_answer(last_user_text)
                if username:
                    criteria = {"assigned_to": username, "active": True}
                    async for event in self._search_and_present_tickets(
                        criteria, response_builder, tenant_config,
                    ):
                        yield event
                    yield response_builder.build_stream_end_event()
                    yield "data: [DONE]\n\n"
                    return

        # ── ticket_browse — general browse, use LLM to extract criteria ──
        if intent == "ticket_browse" or self.is_in_conversation_flow(request.messages):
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

            final_criteria = search_criteria if search_criteria else {"active": True}

            async for event in self._search_and_present_tickets(
                final_criteria, response_builder, tenant_config,
            ):
                yield event

            yield response_builder.build_stream_end_event()
            yield "data: [DONE]\n\n"
            return

        # ── Fallback — shouldn't normally reach here ────────────────────
        content = (
            "I'm not sure what you'd like to do. You can:\n"
            "- Ask me to **list tickets** (e.g. 'show my tickets')\n"
            "- Ask me to **resolve a ticket** (e.g. 'resolve INC0012345')\n"
            "- Ask about **ticket status** or any other question\n\n"
            "<!-- CONVERSATION_FLOW: ticket_browse -->"
        )
        yield response_builder.format_sse_event({"type": "content", "content": content})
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
            "You are an ITSM assistant extracting ServiceNow search criteria from a conversation.\n\n"
            "SUPPORTED CRITERIA KEYS (use ONLY these):\n"
            "- assigned_to: A real person's name or username (e.g. 'John Doe'). NEVER put descriptions or sentences here.\n"
            "- priority: MUST be a number: 1=Critical, 2=High, 3=Moderate, 4=Low\n"
            "- state: MUST be one of: new, in_progress, on_hold, resolved, closed\n"
            "- active: true to exclude resolved/closed tickets. Use for 'open tickets', 'active tickets', etc.\n"
            "- keywords: Keywords to search in ticket descriptions\n"
            "- assignment_group: Team or group name\n"
            "- category: Incident category\n\n"
            "EXAMPLES:\n"
            '  User: "show open tickets" → {"criteria": {"active": true}}\n'
            '  User: "critical tickets" → {"criteria": {"priority": "1", "active": true}}\n'
            '  User: "high priority" → {"criteria": {"priority": "2", "active": true}}\n'
            '  User: "tickets assigned to Beth Anglin" → {"criteria": {"assigned_to": "Beth Anglin", "active": true}}\n'
            '  User: "in progress tickets" → {"criteria": {"state": "in_progress", "active": true}}\n'
            '  User: "show me tickets" (vague) → {"needs_more_info": true, "question": "What criteria would you like to search by? For example: a username, priority level (Critical/High/Moderate/Low), or ticket state (New/In Progress/On Hold)."}\n\n'
            "RULES:\n"
            "- Return ONLY valid JSON, no markdown fences, no extra text.\n"
            "- NEVER put the user's raw sentence into a criteria field.\n"
            "- If the user says a priority word like 'critical', 'high', 'moderate', 'low', map it to the number.\n"
            "- If the user says 'open', 'active', or similar, use {\"active\": true}.\n"
            "- If the user gives a state name, use the state field.\n"
            "- If the request is too vague to search, ask a follow-up question.\n"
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
            model=_CLASSIFIER_MODEL,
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
            # Strip markdown fences and any trailing commentary
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                fence_pos = raw.find("```")
                if fence_pos != -1:
                    raw = raw[:fence_pos].strip()
                else:
                    raw = raw.rstrip("`").strip()

            # Extract first JSON object if LLM added trailing commentary
            brace_start = raw.find("{")
            if brace_start == -1:
                return None
            depth, end = 0, brace_start
            for i, ch in enumerate(raw[brace_start:], brace_start):
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            raw = raw[brace_start:end]

            parsed = json.loads(raw)

            logger.info(
                "[CONVERSATION_BUILDER] LLM extracted search criteria: %s", parsed,
            )

            if parsed.get("needs_more_info"):
                return {
                    "_needs_more_info": True,
                    "_question": parsed.get("question", "Could you provide more details about which tickets you'd like to see?"),
                }

            criteria = parsed.get("criteria", {})

            # Sanity check: reject if assigned_to looks like a sentence, not a name
            assigned = criteria.get("assigned_to", "")
            if assigned and len(assigned.split()) > 4:
                logger.warning(
                    "[CONVERSATION_BUILDER] Rejected suspicious assigned_to value: %s",
                    assigned,
                )
                criteria.pop("assigned_to", None)

            return criteria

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

    async def _fetch_ticket_status(self, incident_number: str) -> dict[str, Any]:
        """Fetch a single incident's details from the ITSM agent."""
        url = f"{self._itsm_agent_url}/api/tickets/{incident_number}"
        logger.info(
            "[CONVERSATION_BUILDER] Fetching ticket status: url=%s", url,
        )
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.json()

    async def _fetch_and_present_ticket_status(
        self,
        incident_number: str,
        response_builder: StreamResponseBuilder,
        tenant_config: "TenantConfig",
    ) -> AsyncIterator[str]:
        """Fetch a single ticket and present its status as formatted content."""
        try:
            ticket = await self._fetch_ticket_status(incident_number)
        except Exception as e:
            logger.error(
                "[CONVERSATION_BUILDER] Ticket status fetch failed: %s", e, exc_info=True,
            )
            err_content = (
                f"I couldn't retrieve details for **{incident_number}**. "
                f"Error: {e}\n\n"
                "Please check that the ITSM orchestrator agent is running."
            )
            yield response_builder.format_sse_event({"type": "content", "content": err_content})
            return

        if ticket.get("error"):
            yield response_builder.format_sse_event({
                "type": "content",
                "content": f"Incident **{incident_number}** was not found in ServiceNow.",
            })
            return

        # Format ticket details
        number = ticket.get("number", incident_number)
        state = ticket.get("state", "Unknown")
        priority = ticket.get("priority", "Unknown")
        assigned_to = ticket.get("assigned_to", "Unassigned") or "Unassigned"
        assignment_group = ticket.get("assignment_group", "—") or "—"
        category = ticket.get("category", "—") or "—"
        short_desc = ticket.get("short_description", "No description") or "No description"
        description = (ticket.get("description", "") or "")[:500]
        opened_at = ticket.get("opened_at", "—") or "—"
        updated_on = ticket.get("sys_updated_on", "—") or "—"
        urgency = ticket.get("urgency", "—") or "—"
        impact = ticket.get("impact", "—") or "—"

        lines = [
            f"## Incident {number}\n",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| **State** | {state} |",
            f"| **Priority** | {priority} |",
            f"| **Urgency** | {urgency} |",
            f"| **Impact** | {impact} |",
            f"| **Assigned To** | {assigned_to} |",
            f"| **Assignment Group** | {assignment_group} |",
            f"| **Category** | {category} |",
            f"| **Opened** | {opened_at} |",
            f"| **Last Updated** | {updated_on} |",
            f"\n**Short Description:** {short_desc}",
        ]
        if description:
            lines.append(f"\n**Description:**\n> {description}")

        # Only offer to resolve if the ticket is not already resolved/closed
        _state_lower = (state or "").lower()
        if _state_lower in ("resolved", "closed"):
            lines.append(
                f"\n\nThis incident is already **{state}**. "
                f"Would you like to **resolve** any other tickets? "
                f"Just tell me the incident number (e.g. *resolve INC0012345*)."
            )
        else:
            lines.append(
                f"\n\nWould you like to **resolve** this incident? "
                f"Just say *resolve {number}*."
            )
        lines.append(f"\n<!-- CONVERSATION_FLOW: ticket_browse -->")

        content = "\n".join(lines)
        yield response_builder.format_sse_event({"type": "content", "content": content})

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
                "- **Username** — e.g. \"show tickets assigned to Beth Anglin\"\n"
                "- **Priority** — e.g. \"critical tickets\" or \"high priority\"\n"
                "- **State** — e.g. \"in progress tickets\" or \"new incidents\"\n\n"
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
            "Would you like to **resolve** any tickets? "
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


# ── Singleton accessor ──────────────────────────────────────────────────────

_conversation_builder_instance: ConversationBuilderService | None = None


def get_conversation_builder_service() -> ConversationBuilderService:
    """Return the singleton ConversationBuilderService instance."""
    global _conversation_builder_instance
    if _conversation_builder_instance is None:
        _conversation_builder_instance = ConversationBuilderService()
    return _conversation_builder_instance
