"""
Conversation Intent Detector (Fully LLM-Based)

All natural-language intent detection is delegated to a single LLM classifier.
The last 5 conversation messages are fed as context so the LLM can understand
the full conversational flow before deciding the intent.

No regex or heuristic gates — the LLM handles negation, typos, sarcasm, and
nuanced phrasing natively.
"""

import json
import logging
import os
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from core.mcp_connector import MCPConnector
from models.chat_completion import ChatCompletionRequest, ChatMessage

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)

# Maximum number of recent messages to feed to the LLM for context.
_MAX_CONTEXT_MESSAGES = 5


@dataclass
class ExecutionIntentResult:
    """Result of LLM-based execution intent classification."""

    should_execute: bool
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)


@dataclass
class UnifiedIntentResult:
    """Result of the unified LLM intent classifier."""

    intent: str
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)

    # All recognised intent values
    VALID_INTENTS = {
        "approve",
        "approve_and_execute",
        "execute",
        "review",
        "modify",
        "new_journey",
        "ppt_yes",
        "ppt_no",
        "explore_yes",
        "explore_no",
        "journey_approach",
        "step_approved",
        "step_rejected",
        "ppt_request",
        "journey_status",
        "phase_output_query",
        "neither",
    }

    @property
    def is_review(self) -> bool:
        return self.intent == "review"

    @property
    def is_approve(self) -> bool:
        return self.intent in ("approve", "approve_and_execute")

    @property
    def is_execute(self) -> bool:
        return self.intent in ("execute", "approve_and_execute")

    @property
    def is_modify(self) -> bool:
        return self.intent == "modify"

    @property
    def is_ppt_request(self) -> bool:
        return self.intent == "ppt_request"

    @property
    def is_journey_status(self) -> bool:
        return self.intent == "journey_status"

    @property
    def is_phase_output_query(self) -> bool:
        return self.intent == "phase_output_query"

    def to_execution_result(self) -> "ExecutionIntentResult":
        return ExecutionIntentResult(
            should_execute=self.is_execute,
            phases=self.phases,
            step_ids=self.step_ids,
        )


@dataclass
class UnifiedRoutingResult:
    """Result of the single unified LLM routing classifier.

    Replaces 3 separate LLM calls (_detect_mid_journey_intent,
    detect_mid_conversation_intent, classify_intent) with one decision.
    """

    intent: str
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)

    VALID_INTENTS = {
        # Routing intents
        "workflow_query",    # route to Workflow Ask Mode (Temporal context)
        # Planning intents (from classify_intent)
        "approve",           # approve the plan (PLAN_READY only)
        "approve_and_execute",  # approve + execute (PLAN_READY only)
        "execute",           # execute already-approved plan (APPROVED only)
        "modify",            # change the plan (PLAN_READY/APPROVED)
        "review",            # review/inspect plan details (PLAN_READY/APPROVED)
        "new_journey",       # start a brand new journey
        # Mid-journey intents (from detect_mid_conversation_intent)
        "ppt_request",       # generate PPT mid-journey (only if execution data exists)
        "journey_status",    # check execution status (only if execution data exists)
        "phase_output_query",  # ask about phase/step results (only if execution data exists)
        # Fallback
        "neither",           # unclear — fall through to LLM streaming
    }

    @property
    def is_workflow_ask_mode(self) -> bool:
        return self.intent == "workflow_query"

    @property
    def is_approve(self) -> bool:
        return self.intent in ("approve", "approve_and_execute")

    @property
    def is_execute(self) -> bool:
        return self.intent in ("execute", "approve_and_execute")

    @property
    def is_modify(self) -> bool:
        return self.intent == "modify"

    @property
    def is_review(self) -> bool:
        return self.intent == "review"

    @property
    def is_new_journey(self) -> bool:
        return self.intent == "new_journey"

    @property
    def is_ppt_request(self) -> bool:
        return self.intent == "ppt_request"

    @property
    def is_journey_status(self) -> bool:
        return self.intent == "journey_status"

    @property
    def is_phase_output_query(self) -> bool:
        return self.intent == "phase_output_query"

    @property
    def is_mid_journey_query(self) -> bool:
        return self.intent in ("ppt_request", "journey_status", "phase_output_query")

    @property
    def is_planning_action(self) -> bool:
        return self.intent in (
            "approve", "approve_and_execute", "execute", "modify", "review"
        )

    def to_unified_intent_result(self) -> "UnifiedIntentResult":
        """Convert to legacy UnifiedIntentResult for backward compatibility."""
        return UnifiedIntentResult(
            intent=self.intent if self.intent in UnifiedIntentResult.VALID_INTENTS else "neither",
            phases=self.phases,
            step_ids=self.step_ids,
        )

    def to_execution_result(self) -> "ExecutionIntentResult":
        return ExecutionIntentResult(
            should_execute=self.is_execute,
            phases=self.phases,
            step_ids=self.step_ids,
        )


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


def _build_context_block(
    messages: list[ChatMessage], conversation_summary: str | None = None
) -> str:
    """Format the last N messages as ``[User]``/``[Assistant]`` conversation.

    Mirrors the format used by ``ASK_MODE_INTENT_PROMPT`` so all LLM
    classifiers see a consistent conversation layout.

    When *conversation_summary* is provided (from the UI), it is prepended
    as a ``[Conversation Summary]`` block before the recent messages to
    give the classifier richer conversational context.  The summary is
    truncated to 2000 characters to respect token budgets.
    """
    parts: list[str] = []

    # Inject conversation summary if available
    if conversation_summary:
        parts.append(f"[Conversation Summary]\n{conversation_summary}")

    recent = _extract_last_n_messages(messages)
    if not recent:
        if parts:
            return "\n\n".join(parts)
        return "No conversation history."
    _ROLE_MAP = {"user": "User", "assistant": "Assistant", "system": "System"}
    lines = []
    for m in recent:
        label = _ROLE_MAP.get(m["role"], m["role"].capitalize())
        lines.append(f"[{label}] {m['content']}")
    parts.append("\n".join(lines))
    return "\n\n".join(parts)


class ConversationIntentDetector:

    async def detect_ppt_word_response(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect a GeneratePPT/Word response. Returns 'ppt', 'word', 'partial_ppt', 'no', or None.

        Feeds last 5 messages to the LLM so it can see the assistant asked
        about PPT/Word generation and classify the user's reply.
        Also detects partial PPT requests (AC-06) when the assistant offered
        a choice between partial and full PPT.
        """
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None

        if not tenant_config:
            return None

        # Generated by GitHub Copilot
        # Check if previous assistant message offered partial PPT choice
        _prev_assistant = None
        for msg in reversed(request.messages):
            if msg.role == "assistant" and msg.content:
                _prev_assistant = msg.content.lower()
                break

        _offered_partial = _prev_assistant and (
            "completed steps only" in _prev_assistant
            or "wait for full completion" in _prev_assistant
            or "partial ppt" in _prev_assistant
        )

        system_prompt = (
            "You are classifying whether the user wants to generate a PowerPoint presentation or a Word document.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "The assistant likely just offered to generate a PPT or Word doc — classify the user's reply.\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"ppt" — user wants to generate the full PPT.\n'
            '    Examples: "ppt", "generate ppt", "presentation", "0"\n'
            '"partial_ppt" — user wants a PPT of completed steps only (not waiting for full completion).\n'
            '    Examples: "partial ppt", "completed steps only", "give me partial ppt now",\n'
            '    "ppt of what is done", "just the completed ones", "partial"\n'
            '"word" — user wants to generate the Word document.\n'
            '    Examples: "word", "generate word", "doc", "document", "1"\n'
            '"no" — user does NOT want to generate either, or wants to wait.\n'
            '    Examples: "no", "no thank you", "skip", "not now", "wait", "wait for full completion", "2"\n'
            '"neither" — message is unrelated to PPT/Word generation.\n'
        )
        valid = {"ppt", "partial_ppt", "word", "no", "neither"}

        try:
            parsed = await self._llm_classify(
                request.messages, system_prompt, tenant_config, valid
            )
            if parsed:
                intent = parsed["intent"]
                logger.info("[PPT_WORD_INTENT] LLM classified: %s", intent)
                if intent in ("ppt", "partial_ppt", "word", "no"):
                    return intent
        except Exception as e:
            logger.error("[PPT_WORD_INTENT] LLM classification failed: %s", e)

        return None

    # ── Mid-conversation PPT request and journey status detection ─────────

    async def detect_mid_conversation_intent(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect mid-conversation PPT requests or journey status queries.

        Returns 'ppt_request', 'journey_status', or None.
        This runs BEFORE the COMPLETE-only PPT check to catch requests
        while the journey is still running or partially completed.
        """
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None

        if not tenant_config:
            return None

        # Generated by GitHub Copilot
        # Fast-path keyword detection for common patterns
        _text = last_user.content.strip().lower()
        _PPT_MID_KEYWORDS = {
            "generate ppt", "create ppt", "make ppt", "ppt now",
            "generate presentation", "create presentation",
            "can you generate the ppt", "give me the ppt",
            "can we generate the ppt", "can we generate ppt",
            "can you generate ppt", "can we generate presentation",
            "partial ppt", "ppt for completed steps",
            "generate a ppt", "make a presentation",
            # Additional natural phrasings
            "generate the ppt", "create the ppt", "make the ppt",
            "generate the presentation", "create the presentation",
            "make the presentation", "build the ppt", "build a ppt",
            "build the presentation", "build a presentation",
            "get the ppt", "get a ppt", "show me the ppt",
            "want a ppt", "want the ppt", "want a presentation",
            "need a ppt", "need the ppt", "need a presentation",
            # Word document keywords
            "generate word", "create word", "make word",
            "generate document", "create document", "make document",
            "generate a word document", "create a word document",
            "generate word doc", "create word doc", "make word doc",
            "can you generate word", "can you generate a document",
            "word document", "word doc", "generate doc", "create doc",
            "need a word document", "need a document", "want a document",
            "make a document", "build a document", "get a document",
            "generate the document", "create the document",
            "ms word", "microsoft word", "docx",
        }
        _STATUS_KEYWORDS = {
            "what's the status", "whats the status", "journey status",
            "how far along", "what step are we on", "current status",
            "progress update", "where are we", "how is my journey",
            "status of my journey", "journey progress", "execution status",
            "how many steps completed", "which step is running",
            "what step is running", "show me the status",
            # Broader patterns — user often says "the status of the workflow/journey"
            "status of the workflow", "status of my workflow",
            "status of the execution", "execution progress",
            "know the status", "check the status", "see the status",
            "tell me the status", "give me the status", "get the status",
            "workflow status", "current step", "what's happening",
            "whats happening", "what is happening", "what's running",
            "whats running", "is it still running", "still running",
        }

        # If the assistant just asked a PPT confirmation question, treat
        # simple yes/no replies as mid-conversation PPT intent so the
        # journey service can proceed or decline without looping.
        _affirmative = {
            "yes", "y", "yes please", "proceed", "go ahead", "continue", "ok", "okay",
        }
        _negative = {
            "no", "n", "nope", "not now", "stop", "cancel",
        }
        _last_assistant = next(
            (m for m in reversed(request.messages) if m.role == "assistant" and m.content),
            None,
        )
        _last_assistant_text = (
            str(_last_assistant.content).lower() if _last_assistant and _last_assistant.content else ""
        )
        if "would you like to proceed with ppt generation" in _last_assistant_text:
            if _text in _affirmative or _text in _negative:
                logger.info(
                    "[MID_CONV_INTENT] Confirmation reply detected after PPT prompt: %s",
                    _text,
                )
                return "ppt_request"

        _PHASE_OUTPUT_KEYWORDS = {
            "output of phase", "result of phase", "results of phase",
            "phase output", "phase result", "phase results",
            "what did phase", "show me phase", "tell me about phase",
            "output of step", "result of step", "results of step",
            "step output", "step result", "step results",
            "what did step", "show me step", "tell me about step",
            "what was the output", "what were the results",
            "show the output", "show the result",
            "what happened in phase", "what happened in step",
            "summarize phase", "summarize step",
            "details of phase", "details of step",
            "phase 1", "phase 2", "phase 3", "phase 4", "phase 5",
            "phase 6", "phase 7", "phase 8", "phase 9", "phase 10",
        }
        if any(kw in _text for kw in _PHASE_OUTPUT_KEYWORDS):
            logger.info("[MID_CONV_INTENT] Fast-path: phase_output_query detected")
            return "phase_output_query"
        if any(kw in _text for kw in _PPT_MID_KEYWORDS):
            logger.info("[MID_CONV_INTENT] Fast-path: ppt_request detected")
            return "ppt_request"
        if any(kw in _text for kw in _STATUS_KEYWORDS):
            logger.info("[MID_CONV_INTENT] Fast-path: journey_status detected")
            return "journey_status"

        # LLM fallback for nuanced phrasing
        system_prompt = (
            "You are classifying whether the user is asking for a PPT/presentation/Word document "
            "generation, asking about the current journey execution status, or asking "
            "about the output/results of a specific phase or step.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"phase_output_query" — user is asking about the output, results, or details of a specific phase or step.\n'
            '    Examples: "what was the output of phase 1?", "show me the results of the Discovery phase", '
            '"what did step 3 produce?", "tell me about the output of phase 2", '
            '"summarize the results of phase 1", "what happened in step 2?"\n'
            '"ppt_request" — user wants to generate a PPT/presentation or Word document NOW (mid-journey or post-journey).\n'
            '    Examples: "can you generate the ppt now?", "give me a partial ppt", '
            '"make a presentation of what we have so far", "generate word document", '
            '"create a document", "can you make a word doc?"\n'
            '"journey_status" — user is asking about the current progress or status of their journey.\n'
            '    Examples: "what\'s the status?", "how far along is my journey?", '
            '"which steps have completed?", "what step are we on?"\n'
            '"neither" — message is about something else entirely.\n'
        )
        valid = {"ppt_request", "journey_status", "phase_output_query", "neither"}

        try:
            parsed = await self._llm_classify(
                request.messages, system_prompt, tenant_config, valid
            )
            if parsed:
                intent = parsed["intent"]
                logger.info("[MID_CONV_INTENT] LLM classified: %s", intent)
                if intent in ("ppt_request", "journey_status", "phase_output_query"):
                    return intent
        except Exception as e:
            logger.error("[MID_CONV_INTENT] LLM classification failed: %s", e)

        return None

    # ── Core LLM classifier ───────────────────────────────────────────────

    async def _llm_classify(
        self,
        messages: list[ChatMessage],
        system_prompt: str,
        tenant_config,
        valid_intents: set[str],
        conversation_summary: str | None = None,
    ) -> dict | None:
        """Send a classification request to the LLM and parse the JSON response.

        Returns the parsed dict on success, or None on failure.
        """
        context_block = _build_context_block(messages, conversation_summary)

        _classifier_req = ChatCompletionRequest(
            model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
            messages=[
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(
                    role="user",
                    content=(
                        f"Conversation:\n"
                        f"{context_block}\n\n"
                        f"The user's LATEST message is from [User] above.\n"
                        f"Output:"
                    ),
                ),
            ],
            temperature=0.0,
            max_tokens=100,
            stream=False,
        )
        _connector = MCPConnector(
            tenant_config=tenant_config,
            include_mcp_tools=False,
        )
        _resp = await _connector.chat_completion(_classifier_req)
        if not (_resp and _resp.choices):
            return None

        raw = (_resp.choices[0].message.content or "").strip()
        # Strip markdown fences if present
        if raw.startswith("```"):
            raw = re.sub(r"^```[a-z]*\n?", "", raw)
            raw = raw.rstrip("`").strip()

        parsed = json.loads(raw)
        intent = parsed.get("intent", "neither")
        if intent not in valid_intents:
            intent = "neither"
        parsed["intent"] = intent
        return parsed

    # ── Ask-mode query classifier (workflow vs. general) ──────────────────

    async def classify_ask_mode_query(
        self,
        messages: list[ChatMessage],
        tenant_config=None,
        conversation_summary: str | None = None,
    ) -> str:
        """Classify an ask-mode query as 'workflow' or 'general'.

        Uses LLM classification to determine whether the user's latest
        message is asking about a previously executed workflow (phases,
        steps, status, results, errors) or is a general/enterprise
        knowledge question.

        Returns ``"workflow"`` or ``"general"``.
        """
        if not messages:
            return "general"

        last_user_msg = ""
        for msg in reversed(messages):
            if getattr(msg, "role", None) == "user":
                last_user_msg = (
                    msg.text_content
                    if hasattr(msg, "text_content") and msg.text_content
                    else (msg.content or "")
                )
                break

        if not last_user_msg.strip():
            return "general"

        if not tenant_config:
            logger.warning(
                "[ASK_MODE_CLASSIFY] No tenant_config — defaulting to 'general'"
            )
            return "general"

        system_prompt = (
            "You are classifying a user's question in an AI assistant that has BOTH:\n"
            "1. Workflow execution data — phases, steps, status, outputs, errors from a previously executed workflow.\n"
            "2. General enterprise knowledge — products, solutions, assets, services.\n\n"
            "Determine whether the user is asking about the EXECUTED WORKFLOW or asking a GENERAL question.\n\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"workflow" — the user is asking about the executed workflow.\n'
            "    This includes questions about: phases, steps, execution status, results,\n"
            "    outputs, errors, failures, what happened, what ran, step details, duration,\n"
            "    which steps completed/failed/skipped, tool outputs, execution summary,\n"
            "    what was the result of a specific phase or step, retry status, approvals.\n"
            '    Examples: "what was the status of phase 2?", "did the data migration step complete?",\n'
            '    "which steps failed?", "show me the output of step 3", "what happened during execution?",\n'
            '    "how many steps completed?", "what errors occurred?", "summarize the execution",\n'
            '    "tell me about the results", "what was the output?"\n\n'
            '"general" — the user is asking a general knowledge question unrelated to the workflow execution.\n'
            "    This includes questions about: products, solutions, enterprise services,\n"
            "    general knowledge, greetings, or anything NOT about the specific workflow run.\n"
            '    Examples: "what is Accenture Reinvention Console?", "tell me about cloud migration best practices",\n'
            '    "hello", "what can you help me with?", "explain microservices architecture"\n'
        )
        valid = {"workflow", "general"}

        try:
            parsed = await self._llm_classify(
                messages, system_prompt, tenant_config, valid,
                conversation_summary=conversation_summary,
            )
            if parsed:
                intent = parsed["intent"]
                logger.info("[ASK_MODE_CLASSIFY] LLM classified query as: %s", intent)
                return intent
        except Exception as e:
            logger.error(
                "[ASK_MODE_CLASSIFY] LLM classification failed: %s — defaulting to 'general'",
                e,
            )

        return "general"

    # ── Unified intent classifier ──────────────────────────────────────────

    async def classify_intent(
        self,
        request: ChatCompletionRequest,
        tenant_config=None,
        workflow_state: str | None = None,
        conversation_summary: str | None = None,
    ) -> UnifiedIntentResult:
        """Classify the user's intent via a single LLM call.

        Feeds the last 5 messages as context so the LLM understands the
        full conversational flow before deciding.

        Returns a UnifiedIntentResult whose ``intent`` is one of:
        ``approve``, ``approve_and_execute``, ``execute``, ``modify``,
        ``new_journey``, ``neither``.
        """
        if not request.messages:
            return UnifiedIntentResult(intent="neither")

        if not tenant_config:
            logger.warning(
                "[UNIFIED_INTENT] No tenant_config — returning 'neither' as safe default"
            )
            return UnifiedIntentResult(intent="neither")

        # ── Deterministic fast-path for obvious keywords ───────────────────
        # Prevents LLM misclassification of simple, unambiguous commands.
        last_user_msg = ""
        for msg in reversed(request.messages):
            if msg.role == "user" and msg.content:
                last_user_msg = msg.content.strip()
                break
        if not last_user_msg:
            return UnifiedIntentResult(intent="neither")

        logger.info(
            "\n############################################# CLASSIFY_INTENT START #############################################\n"
            "  user_message  = '%s'\n"
            "  workflow_state = %s\n"
            "#############################################################################################################",
            last_user_msg,
            workflow_state,
        )

        _normalised = last_user_msg.lower().strip().rstrip("!.?")
        _EXECUTE_KEYWORDS = {
            "execute",
            "run",
            "go",
            "start",
            "proceed",
            "yes",
            "do it",
            "ship it",
            "let's go",
            "go ahead",
            "run it",
            "execute the plan",
            "run the plan",
            "execute it",
            "yes execute",
            "yes run",
            "yes please",
        }
        _REVIEW_KEYWORDS = {
            "review",
            "review step by step",
            "step by step",
            "walk through",
            "walk me through",
            "show steps",
            "show me steps",
            "stepwise",
        }
        _APPROVE_KEYWORDS = {
            "approve",
            "approved",
            "lgtm",
            "looks good",
            "i agree",
            "that works",
            "looks great",
        }
        # ── Modify fast-path (must run BEFORE review) ─────────────────────
        # Words like "add", "remove", "delete", "change" are unambiguous
        # modify signals even if the message also contains "review" as
        # part of a step name (e.g. "add 4th step as client data review").
        _MODIFY_PREFIXES = (
            "add ",
            "add a ",
            "remove ",
            "delete ",
            "change ",
            "update ",
            "modify ",
            "rename ",
            "replace ",
            "swap ",
            "reorder ",
            "merge ",
            "split ",
            "move ",
            "insert ",
        )
        if workflow_state in ("APPROVED", "PLAN_READY") and any(
            _normalised.startswith(p) for p in _MODIFY_PREFIXES
        ):
            logger.info(
                "\n############################################# FAST-PATH HIT ##############################################\n"
                "  DETERMINISTIC: '%s' → intent=modify  |  state=%s\n"
                "  (skipping LLM call — modify prefix matched)\n"
                "#############################################################################################################",
                last_user_msg,
                workflow_state,
            )
            return UnifiedIntentResult(intent="modify")

        # Recognize 'review' intent in both PLAN_READY and APPROVED
        # Check exact match first, then substring patterns for natural phrasing.
        # Note: bare "review" is only in exact-match keywords, NOT substrings,
        # to avoid false positives like "add a data review step".
        _REVIEW_SUBSTRINGS = {
            "show me step",
            "show me the step",
            "show step",
            "walk through",
            "walk me through",
            "step by step",
            "go through step",
            "explain step",
            "detail step",
            "details of step",
            "i want to review",
            "let me review",
            "want to review",
            "review the plan",
            "review the step",
            "review step",
        }
        if workflow_state in ("APPROVED", "PLAN_READY") and (
            _normalised in _REVIEW_KEYWORDS
            or any(sub in _normalised for sub in _REVIEW_SUBSTRINGS)
        ):
            logger.info(
                "\n############################################# FAST-PATH HIT ##############################################\n"
                "  DETERMINISTIC: '%s' → intent=review  |  state=%s\n"
                "  (skipping LLM call — keyword matched)\n"
                "#############################################################################################################",
                last_user_msg,
                workflow_state,
            )
            return UnifiedIntentResult(intent="review")
        if workflow_state == "APPROVED" and _normalised in _EXECUTE_KEYWORDS:
            logger.info(
                "\n############################################# FAST-PATH HIT ##############################################\n"
                "  DETERMINISTIC: '%s' → intent=execute  |  state=%s\n"
                "  (skipping LLM call — keyword matched)\n"
                "#############################################################################################################",
                last_user_msg,
                workflow_state,
            )
            return UnifiedIntentResult(intent="execute")
        if workflow_state == "PLAN_READY" and _normalised in _EXECUTE_KEYWORDS:
            logger.info(
                "\n############################################# FAST-PATH HIT ##############################################\n"
                "  DETERMINISTIC: '%s' → intent=approve_and_execute  |  state=%s\n"
                "  (skipping LLM call — keyword matched)\n"
                "#############################################################################################################",
                last_user_msg,
                workflow_state,
            )
            return UnifiedIntentResult(intent="approve_and_execute")
        if workflow_state == "PLAN_READY" and _normalised in _APPROVE_KEYWORDS:
            logger.info(
                "\n############################################# FAST-PATH HIT ##############################################\n"
                "  DETERMINISTIC: '%s' → intent=approve  |  state=%s\n"
                "  (skipping LLM call — keyword matched)\n"
                "#############################################################################################################",
                last_user_msg,
                workflow_state,
            )
            return UnifiedIntentResult(intent="approve")

        # ── Build state-specific prompt ────────────────────────────────────
        state_hint = (
            f"The workflow is currently in **{workflow_state}** state.\n"
            if workflow_state
            else "No active workflow state.\n"
        )

        approved_hint = ""
        if workflow_state == "APPROVED":
            approved_hint = (
                "\nCRITICAL — APPROVED STATE RULES:\n"
                "The plan is already approved. The assistant just asked the user whether "
                "they want to review, execute, or make amendments.\n"
                '- If the user says "nope", "no", "nah", "no thanks", "nothing", '
                '"I\'m good", "all good", "no changes", "no modifications", or any '
                "negative/dismissive response to the amendments question → classify as "
                '"execute" (they have no amendments, so proceed).\n'
                '- Only classify as "neither" if the user asks a genuinely unrelated '
                "question or makes a greeting.\n"
            )

        system_prompt = (
            "You are an intent classifier for a journey/workflow planning system.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "Analyse the full conversation context — especially the assistant's last question —\n"
            "to understand the user's LATEST message intent.\n"
            "Reply with ONLY a compact JSON object — no extra text, no markdown fences.\n\n"
            "IMPORTANT RULES:\n"
            "- Focus on the USER'S INTENT, not exact spelling. Users often make typos.\n"
            "- Interpret misspellings like 'exeute', 'excute', 'exicute' as 'execute'.\n"
            "- Understand negation: 'no changes needed' means approval, NOT modification.\n"
            "- Use the conversation context to understand what the assistant last asked.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>", "phases": [], "step_ids": []}\n\n'
            "Possible intent values:\n"
            '"approve" — user approves/agrees with the plan but is NOT explicitly asking to run it.\n'
            '    Examples: "looks good", "approved", "lgtm", "I agree", "that works"\n'
            '"approve_and_execute" — user approves AND wants to run it right now.\n'
            '    Examples: "execute", "run it", "let\'s go", "ship it", "proceed", "go ahead"\n'
            '"execute" — user wants to run an already-approved workflow.\n'
            '    Examples: "execute", "run", "go", "start", "yes"\n'
            '"modify" — user wants to change the existing plan.\n'
            '    Examples: "add a step", "remove phase 3", "change the order", "update the plan"\n'
            '"review" — user wants to review, inspect, or see details of the plan or specific steps.\n'
            '    Examples: "review", "show me step 3", "I want to review step 3", "walk me through",\n'
            '    "step by step", "show steps", "show me the step", "explain step 2"\n'
            '"new_journey" — user is describing a brand new goal/project/initiative, NOT acting on the current plan.\n'
            '    Examples: "I want to build a new e-commerce platform", "help me create a mobile app",\n'
            '    "new project for migrating our database", long descriptive messages about a new idea\n'
            '"neither" — question, greeting, form submission, or unclear intent.\n\n'
            f"{state_hint}"
            f"{approved_hint}"
            'Populate "phases" and "step_ids" ONLY when intent involves execution '
            "and the user specified particular phases or steps. Otherwise leave as empty arrays.\n\n"
            "IMPORTANT: If the user expresses positive agreement or an instruction "
            "to proceed — even casually — choose approve_and_execute over approve."
        )

        valid = {
            "approve",
            "approve_and_execute",
            "execute",
            "review",
            "modify",
            "new_journey",
            "neither",
        }

        try:
            parsed = await self._llm_classify(
                request.messages, system_prompt, tenant_config, valid,
                conversation_summary=conversation_summary,
            )
            if parsed:
                intent = parsed["intent"]
                phases = [str(p) for p in (parsed.get("phases") or [])]
                step_ids = [str(s) for s in (parsed.get("step_ids") or [])]
                logger.info(
                    "\n############################################# LLM CLASSIFY RESULT ########################################\n"
                    "  LLM returned: intent=%s  |  state=%s\n"
                    "  phases=%r  |  step_ids=%r\n"
                    "  is_execute=%s  |  is_approve=%s  |  is_modify=%s\n"
                    "#############################################################################################################",
                    intent,
                    workflow_state,
                    phases,
                    step_ids,
                    intent in ("execute", "approve_and_execute"),
                    intent in ("approve", "approve_and_execute"),
                    intent == "modify",
                )
                return UnifiedIntentResult(
                    intent=intent, phases=phases, step_ids=step_ids
                )
        except Exception as e:
            logger.error("[UNIFIED_INTENT] LLM classification failed: %s", e)

        logger.warning(
            "\n############################################# LLM FALLBACK ##############################################\n"
            "  LLM unavailable — returning intent=neither (safe default)  |  state=%s\n"
            "#############################################################################################################",
            workflow_state,
        )
        return UnifiedIntentResult(intent="neither")

    # ── PPT response detection (LLM-based) ─────────────────────────────────

    async def detect_ppt_response(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect a GeneratePPT response. Returns 'yes', 'no', or None.

        Feeds last 5 messages to the LLM so it can see the assistant asked
        about PPT generation and classify the user's reply.
        """
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None

        if not tenant_config:
            return None

        system_prompt = (
            "You are classifying whether the user wants to generate a PowerPoint presentation.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "The assistant likely just offered to generate a PPT — classify the user's reply.\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"ppt_yes" — user wants to generate the PPT.\n'
            '    Examples: "yes", "generate ppt", "sure", "go ahead", "yes please", "0"\n'
            '"ppt_no" — user does NOT want to generate the PPT.\n'
            '    Examples: "no", "no thank you", "skip", "not now", "1"\n'
            '"neither" — message is unrelated to PPT generation.\n'
        )
        valid = {"ppt_yes", "ppt_no", "neither"}

        try:
            parsed = await self._llm_classify(
                request.messages, system_prompt, tenant_config, valid
            )
            if parsed:
                intent = parsed["intent"]
                logger.info("[PPT_INTENT] LLM classified: %s", intent)
                if intent == "ppt_yes":
                    return "yes"
                if intent == "ppt_no":
                    return "no"
        except Exception as e:
            logger.error("[PPT_INTENT] LLM classification failed: %s", e)

        return None

    # ── Explore journey response detection (LLM-based) ─────────────────────

    async def detect_explore_journey_response(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Detect an ExploreJourney response. Returns 'yes', 'no', or None.

        Feeds last 5 messages to the LLM for context.
        """
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None

        if not tenant_config:
            return None

        system_prompt = (
            "You are classifying whether the user wants to start a new journey exploration.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "The assistant likely just asked if they want to explore a new journey.\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"explore_yes" — user wants to start a new journey.\n'
            '    Examples: "yes", "yes, start new journey", "sure", "let\'s go", "0"\n'
            '"explore_no" — user does NOT want to continue.\n'
            '    Examples: "no", "no, I\'m done", "that\'s all", "I\'m finished", "1"\n'
            '"neither" — message is unrelated to the explore journey question.\n'
        )
        valid = {"explore_yes", "explore_no", "neither"}

        try:
            parsed = await self._llm_classify(
                request.messages, system_prompt, tenant_config, valid
            )
            if parsed:
                intent = parsed["intent"]
                logger.info("[EXPLORE_INTENT] LLM classified: %s", intent)
                if intent == "explore_yes":
                    return "yes"
                if intent == "explore_no":
                    return "no"
        except Exception as e:
            logger.error("[EXPLORE_INTENT] LLM classification failed: %s", e)

        return None

    # ── New journey goal detection (LLM-based) ─────────────────────────────

    @staticmethod
    async def is_new_journey_goal(
        text: str, tenant_config=None, messages: list[ChatMessage] | None = None
    ) -> bool:
        """Return True if the message describes a new journey/goal.

        When tenant_config is provided, uses LLM with conversation context.
        Falls back to False (safe default) if LLM is unavailable.
        """
        if not text or not text.strip():
            return False

        if not tenant_config:
            return False

        context_msgs = messages or [ChatMessage(role="user", content=text)]

        system_prompt = (
            "You are classifying whether the user's latest message describes a NEW journey, "
            "project, goal, or initiative — as opposed to acting on an existing plan "
            "(approving, executing, modifying, reviewing, asking questions about it).\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"new_journey" — user is describing a brand new goal, product, project, or initiative.\n'
            '    Examples: "I want to build an e-commerce platform", "help me migrate our database",\n'
            '    "new project for creating a mobile banking app", long descriptive messages about ideas\n'
            '"neither" — user is acting on an existing plan, asking questions, greeting, or anything else.\n'
            '    Examples: "approve", "execute", "add a step", "looks good", "what does phase 2 do?"\n'
        )
        valid = {"new_journey", "neither"}

        try:
            _connector = MCPConnector(
                tenant_config=tenant_config,
                include_mcp_tools=False,
            )
            context_block = _build_context_block(context_msgs)
            _classifier_req = ChatCompletionRequest(
                model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                messages=[
                    ChatMessage(role="system", content=system_prompt),
                    ChatMessage(
                        role="user",
                        content=(
                            f"Conversation:\n"
                            f"{context_block}\n\n"
                            f"The user's LATEST message is from [User] above.\n"
                            f"Output:"
                        ),
                    ),
                ],
                temperature=0.0,
                max_tokens=30,
                stream=False,
            )
            _resp = await _connector.chat_completion(_classifier_req)
            if _resp and _resp.choices:
                raw = (_resp.choices[0].message.content or "").strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```[a-z]*\n?", "", raw)
                    raw = raw.rstrip("`").strip()
                parsed = json.loads(raw)
                intent = parsed.get("intent", "neither")
                logger.info("[NEW_JOURNEY_INTENT] LLM classified: %s", intent)
                return intent == "new_journey"
        except Exception as e:
            logger.error("[NEW_JOURNEY_INTENT] LLM classification failed: %s", e)

        return False

    # ── HITL step decision detection (LLM-based) ──────────────────────────

    async def detect_step_decision_intent(
        self, message: str, tenant_config=None
    ) -> dict | None:
        """Detect if a user message is approving or rejecting a paused HITL step.

        Uses LLM classification with context. Returns
        {"decision": "approved"|"rejected", "comment": str} or None.
        """
        if not message or not message.strip():
            return None

        if not tenant_config:
            return None

        system_prompt = (
            "A workflow step has been paused for human approval.\n"
            "Classify the user's message. Reply with ONLY a compact JSON object.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"step_approved" — user approves or agrees.\n'
            '    Examples: "yes", "lgtm", "looks good", "go ahead", "ship it", '
            '"proceed", "confirm", "approved", "sounds good"\n'
            '"step_rejected" — user rejects or declines.\n'
            '    Examples: "no", "reject", "stop", "don\'t proceed", "deny", '
            '"block", "not ok", "hold on"\n'
            '"neither" — message is a question, comment, or unrelated.\n'
        )
        valid = {"step_approved", "step_rejected", "neither"}

        msgs = [ChatMessage(role="user", content=message)]

        try:
            parsed = await self._llm_classify(msgs, system_prompt, tenant_config, valid)
            if parsed:
                intent = parsed["intent"]
                logger.info("[HITL_INTENT] LLM classified: %s", intent)
                if intent == "step_approved":
                    return {"decision": "approved", "comment": message.strip()}
                if intent == "step_rejected":
                    return {"decision": "rejected", "comment": message.strip()}
                return None
        except Exception as e:
            logger.error("[HITL_INTENT] LLM classification failed: %s", e)

        return None

    # ── Journey approach selection detection (LLM-based) ──────────────────

    async def is_journey_approach_selection(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> bool:
        """Detect if the latest message is a Journey Approach form submission.

        Uses LLM with last 5 messages as context.
        """
        if not request.messages:
            return False

        latest_msg = None
        for msg in reversed(request.messages):
            if msg.role == "user":
                latest_msg = msg
                break
        if not latest_msg or not latest_msg.content:
            return False

        if not tenant_config:
            return False

        system_prompt = (
            "You are classifying whether the user's message is a Journey Approach form submission.\n"
            "A Journey Approach form submission selects HOW to build the journey — e.g.\n"
            "'adapt existing journey', 'create new journey from scratch', or a specific method.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "Reply with ONLY a compact JSON object — no extra text.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>"}\n\n'
            "Possible intent values:\n"
            '"journey_approach" — user is submitting a journey approach selection.\n'
            '    Examples: "journey approach: adapt existing journey", "create new journey from scratch",\n'
            '    "methodone", "adapt existing journey"\n'
            '"neither" — message is regular conversation, not a form submission.\n'
        )
        valid = {"journey_approach", "neither"}

        try:
            parsed = await self._llm_classify(
                request.messages, system_prompt, tenant_config, valid
            )
            if parsed:
                intent = parsed["intent"]
                logger.info("[JOURNEY_APPROACH_INTENT] LLM classified: %s", intent)
                return intent == "journey_approach"
        except Exception as e:
            logger.error("[JOURNEY_APPROACH_INTENT] LLM classification failed: %s", e)

        return False

    # ── Completed execution context scan ───────────────────────────────────
    # This scans assistant messages for execution output markers — it is NOT
    # user intent detection, so it stays deterministic (no LLM needed).

    def detect_completed_execution_in_context(
        self, request: ChatCompletionRequest
    ) -> bool:
        """Returns True when conversation history contains evidence of completed execution."""
        execution_markers = [
            "journey summary",
            "steps completed",
            "workflow execution complete",
            "journey has been executed",
            "journey_status",
            "execution finished",
            "✅ completed:",
            "❌ failed:",
        ]
        for msg in reversed(request.messages):
            if msg.role == "assistant" and msg.content:
                content_lower = msg.content.lower()
                if any(marker in content_lower for marker in execution_markers):
                    return True
        return False

    # ── Legacy wrappers ────────────────────────────────────────────────────

    async def detect_plan_approval_intent(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Legacy wrapper. Delegates to classify_intent with PLAN_READY state."""
        result = await self.classify_intent(
            request, tenant_config, workflow_state="PLAN_READY"
        )
        if result.is_approve:
            return "approve"
        if result.is_modify:
            return "request_changes"
        return None

    async def detect_execution_intent(
        self, request: ChatCompletionRequest, tenant_config
    ) -> "ExecutionIntentResult":
        """Legacy wrapper. Delegates to classify_intent with APPROVED state."""
        result = await self.classify_intent(
            request, tenant_config, workflow_state="APPROVED"
        )
        return result.to_execution_result()

    # ── Unified Routing Classifier ─────────────────────────────────────────

    async def classify_unified_intent(
        self,
        messages: list[ChatMessage],
        tenant_config,
        workflow_state: str | None = None,
        has_execution_data: bool = False,
        execution_progress: str | None = None,
        has_active_form: bool = False,
        conversation_summary: str | None = None,
    ) -> UnifiedRoutingResult:
        """Single LLM call that replaces 3 separate classifiers.

        Combines the logic of:
        - _detect_mid_journey_intent (journey vs general routing)
        - detect_mid_conversation_intent (ppt_request, journey_status, phase_output_query)
        - classify_intent (approve, execute, modify, review, new_journey)

        The LLM receives workflow state + execution context so it can make
        state-aware decisions. Explicit constraints in the prompt prevent
        invalid intents for the current state.

        Args:
            messages: Full conversation messages (last 5 used for context).
            tenant_config: Tenant configuration for LLM access.
            workflow_state: Current workflow state (PLAN_READY, APPROVED, COMPLETE, etc.) or None.
            has_execution_data: Whether execution has started (steps running/completed).
            execution_progress: Human-readable progress string (e.g., "3/10 steps completed").
            has_active_form: Whether a context-gathering form is active in conversation.

        Returns:
            UnifiedRoutingResult with intent from the combined intent space.
        """
        if not messages:
            return UnifiedRoutingResult(intent="neither")

        if not tenant_config:
            logger.warning(
                "[UNIFIED_ROUTING] No tenant_config — returning 'neither' as safe default"
            )
            return UnifiedRoutingResult(intent="neither")

        # Extract the last user message for logging
        last_user_msg = ""
        for msg in reversed(messages):
            if msg.role == "user" and msg.content:
                last_user_msg = msg.content.strip()
                break

        if not last_user_msg:
            return UnifiedRoutingResult(intent="neither")

        logger.info(
            "\n############################################# UNIFIED_ROUTING START #############################################\n"
            "  user_message   = '%s'\n"
            "  workflow_state  = %s\n"
            "  has_execution   = %s\n"
            "  exec_progress   = %s\n"
            "  has_active_form = %s\n"
            "#############################################################################################################",
            last_user_msg[:100],
            workflow_state,
            has_execution_data,
            execution_progress,
            has_active_form,
        )

        # ── Build state constraints ────────────────────────────────────────
        state_constraints = self._build_unified_state_constraints(
            workflow_state=workflow_state,
            has_execution_data=has_execution_data,
            execution_progress=execution_progress,
            has_active_form=has_active_form,
        )

        system_prompt = self._build_unified_system_prompt(state_constraints)

        valid_intents = UnifiedRoutingResult.VALID_INTENTS

        try:
            parsed = await self._llm_classify(
                messages, system_prompt, tenant_config, valid_intents,
                conversation_summary=conversation_summary,
            )
            if parsed:
                intent = parsed.get("intent", "neither")
                phases = [str(p) for p in (parsed.get("phases") or [])]
                step_ids = [str(s) for s in (parsed.get("step_ids") or [])]

                # Validate intent against current state constraints
                intent = self._validate_intent_for_state(
                    intent, workflow_state, has_execution_data
                )

                logger.info(
                    "\n############################################# UNIFIED_ROUTING RESULT ########################################\n"
                    "  intent          = %s\n"
                    "  workflow_state   = %s\n"
                    "  phases           = %r\n"
                    "  step_ids         = %r\n"
                    "#############################################################################################################",
                    intent,
                    workflow_state,
                    phases,
                    step_ids,
                )
                return UnifiedRoutingResult(
                    intent=intent, phases=phases, step_ids=step_ids
                )
        except Exception as e:
            logger.error("[UNIFIED_ROUTING] LLM classification failed: %s", e)

        logger.warning(
            "[UNIFIED_ROUTING] Returning 'neither' as safe fallback  |  state=%s",
            workflow_state,
        )
        return UnifiedRoutingResult(intent="neither")

    def _build_unified_state_constraints(
        self,
        workflow_state: str | None,
        has_execution_data: bool,
        execution_progress: str | None,
        has_active_form: bool,
    ) -> str:
        """Build state-specific constraint block for the unified prompt."""
        lines = []

        # Current state description
        if not workflow_state:
            lines.append("CURRENT STATE: No active workflow exists.")
            lines.append("VALID INTENTS: new_journey, ppt_request, neither")
            lines.append(
                "INVALID INTENTS: approve, approve_and_execute, execute, modify, "
                "review, journey_status, phase_output_query, workflow_query"
            )
            lines.append(
                "RULES:\n"
                "- If user asks for PPT/presentation/Word document generation → 'ppt_request'\n"
                "- If user describes a new goal/project → 'new_journey'\n"
                "- For any other message (questions, greetings, etc.) → 'neither' (fallback LLM will handle)"
            )
        elif workflow_state == "PLAN_READY":
            lines.append(
                "CURRENT STATE: A plan has been generated and is awaiting user review/approval. "
                "Execution has NOT started."
            )
            lines.append(
                "VALID INTENTS: approve, approve_and_execute, modify, review, "
                "new_journey, ppt_request, neither"
            )
            lines.append(
                "INVALID INTENTS: execute, journey_status, phase_output_query, workflow_query"
            )
            lines.append(
                "RULES:\n"
                "- If user agrees/approves the plan without asking to run → 'approve'\n"
                "- If user agrees AND wants to run it now (proceed, go ahead, execute, run it) → 'approve_and_execute'\n"
                "- If user wants to change/add/remove steps → 'modify'\n"
                "- If user wants to see details or walk through steps → 'review'\n"
                "- If user describes a completely new project/goal → 'new_journey'\n"
                "- If user asks for PPT/presentation/Word document generation → 'ppt_request'\n"
                "- For any other message (questions, greetings, contextual queries) → 'neither' (fallback LLM will handle)\n"
                "- Status/output intents are FORBIDDEN — execution has not started, no data exists"
            )
            if has_active_form:
                lines.append(
                    "\nFORM CONTEXT: A context-gathering form is active. "
                    "If the user's message looks like a form answer (short text, "
                    "option selection, value entry), treat it as part of the journey "
                    "building flow → 'neither' (let it fall through to the form handler)."
                )
        elif workflow_state == "APPROVED":
            lines.append(
                "CURRENT STATE: The plan is approved and ready for execution."
            )
            if has_execution_data:
                lines.append(
                    f"Execution is IN PROGRESS. {execution_progress or ''}"
                )
                lines.append(
                    "VALID INTENTS: execute, modify, review, new_journey, "
                    "ppt_request, journey_status, phase_output_query, neither"
                )
                lines.append("INVALID INTENTS: approve, approve_and_execute, workflow_query")
                lines.append(
                    "RULES:\n"
                    "- If user asks for PPT/presentation/Word document generation → 'ppt_request'\n"
                    "- If user asks about current status/progress → 'journey_status'\n"
                    "- If user asks about output/results of a specific phase or step → 'phase_output_query'\n"
                    "- If user says execute/run/go/proceed → 'execute'\n"
                    "- If user wants to change the plan → 'modify'\n"
                    "- For any other message (questions, contextual queries) → 'neither' (fallback LLM will handle)"
                )
            else:
                lines.append("Execution has NOT started yet.")
                lines.append(
                    "VALID INTENTS: execute, modify, review, new_journey, ppt_request, neither"
                )
                lines.append(
                    "INVALID INTENTS: approve, approve_and_execute, "
                    "journey_status, phase_output_query, workflow_query"
                )
                lines.append(
                    "RULES:\n"
                    "- If user says execute/run/go/proceed/yes → 'execute'\n"
                    "- If user says no/nope/no changes/nothing/I'm good (declining amendments) → 'execute' "
                    "(they have no amendments, so proceed with execution)\n"
                    "- If user wants to change the plan → 'modify'\n"
                    "- If user wants to review/inspect → 'review'\n"
                    "- If user asks for PPT/presentation/Word document generation → 'ppt_request'\n"
                    "- For any other message (questions, contextual queries) → 'neither' (fallback LLM will handle)"
                )
            if has_active_form:
                lines.append(
                    "\nFORM CONTEXT: A context-gathering form is active. "
                    "Short form-like answers should be 'neither' (form handler will process them)."
                )
        elif workflow_state == "COMPLETE":
            lines.append(
                "CURRENT STATE: The workflow execution is COMPLETE."
            )
            if execution_progress:
                lines.append(f"Execution summary: {execution_progress}")
            lines.append(
                "VALID INTENTS: workflow_query, ppt_request, "
                "journey_status, phase_output_query, new_journey, neither"
            )
            lines.append(
                "INVALID INTENTS: approve, approve_and_execute, execute, modify, review"
            )
            lines.append(
                "RULES:\n"
                "- If user asks about execution results, what happened, outputs → 'workflow_query'\n"
                "- If user asks for PPT/presentation → 'ppt_request'\n"
                "- If user asks about status/progress → 'journey_status'\n"
                "- If user asks about a specific phase/step output → 'phase_output_query'\n"
                "- If user wants to start a new project/journey → 'new_journey'\n"
                "- For any other message (greetings, unrelated questions) → 'neither' (fallback LLM will handle)"
            )
        else:
            # Unknown/other state (PAUSED, LIVE, THINKING, etc.)
            lines.append(f"CURRENT STATE: Workflow is in {workflow_state} state.")
            if has_execution_data:
                lines.append(
                    f"Execution data available. {execution_progress or ''}"
                )
                lines.append(
                    "VALID INTENTS: workflow_query, ppt_request, "
                    "journey_status, phase_output_query, new_journey, neither"
                )
            else:
                lines.append(
                    "VALID INTENTS: new_journey, ppt_request, journey_status, execute, approve, approve_and_execute, modify, neither"
                )
                lines.append(
                    "RULES:\n"
                    "- If user says execute/run/proceed/go ahead/approve → 'execute' or 'approve_and_execute'\n"
                    "- If user wants to change/add/remove steps or modify the plan → 'modify'\n"
                    "- If user asks for PPT/presentation/Word document generation or asks about PPT/document capability → 'ppt_request'\n"
                    "- If user asks about current status/progress → 'journey_status'\n"
                    "- If user describes a new goal/project → 'new_journey'\n"
                    "- For any other message (questions, contextual follow-ups) → 'neither' (fallback LLM will handle)"
                )
            lines.append(
                "INVALID INTENTS: review"
            )
            if has_active_form:
                lines.append(
                    "\nFORM CONTEXT: A context-gathering form is active. "
                    "If the user's message looks like a form answer (short text, "
                    "option selection, value entry), treat it as 'neither' (form handler). "
                    "However, if the user explicitly asks about PPT generation, status, or "
                    "a new journey, classify it as the appropriate intent — NOT as a form answer."
                )

        return "\n".join(lines)

    def _build_unified_system_prompt(self, state_constraints: str) -> str:
        """Build the full system prompt for the unified classifier."""
        return (
            "You are a SINGLE unified intent classifier for a journey/workflow planning and execution system.\n"
            "You will receive the recent conversation as [User] and [Assistant] messages.\n"
            "Analyse the full conversation context — especially the assistant's last question —\n"
            "to understand the user's LATEST message intent.\n\n"
            "Reply with ONLY a compact JSON object — no extra text, no markdown fences.\n\n"
            "JSON schema:\n"
            '{"intent": "<value>", "phases": [], "step_ids": []}\n\n'
            "IMPORTANT RULES:\n"
            "- Focus on the USER'S INTENT, not exact spelling. Users often make typos.\n"
            "- Interpret misspellings like 'exeute', 'excute', 'exicute' as 'execute'.\n"
            "- Understand negation: 'no changes needed' after approval prompt means they want to proceed.\n"
            "- Use the conversation context to understand what the assistant last asked.\n"
            "- RESPECT STATE CONSTRAINTS — never return an intent marked as INVALID.\n\n"
            "INTENT DEFINITIONS:\n\n"
            '"workflow_query" — user is asking about results/outputs/details of a COMPLETED workflow execution.\n'
            '    Examples: "what was the output of phase 1?", "summarize the execution", "what errors occurred?"\n\n'
            '"approve" — user approves/agrees with the plan but is NOT explicitly asking to run it.\n'
            '    Examples: "looks good", "approved", "lgtm", "I agree", "that works"\n\n'
            '"approve_and_execute" — user approves AND wants to run it right now.\n'
            '    Examples: "execute", "run it", "let\'s go", "ship it", "proceed", "go ahead", "yes"\n\n'
            '"execute" — user wants to run an already-approved workflow.\n'
            '    Examples: "execute", "run", "go", "start", "yes", "do it"\n\n'
            '"modify" — user wants to change the existing plan.\n'
            '    Examples: "add a step", "remove phase 3", "change the order", "update the plan"\n\n'
            '"review" — user wants to review, inspect, or see details of the plan.\n'
            '    Examples: "review", "show me step 3", "walk me through", "step by step"\n\n'
            '"new_journey" — user is describing a brand new goal/project, NOT acting on current plan.\n'
            '    Examples: "I want to build a new e-commerce platform", "help me create a mobile app"\n\n'
            '"ppt_request" — user wants to generate a PPT/presentation OR a Word document, asks about '
            'PPT/Word generation capability, or inquires whether PPT/document can be generated.\n'
            '    Examples: "generate ppt", "create presentation", "can you make a ppt?", '
            '"will you be able to generate ppt?", "can I get a ppt?", "is ppt generation available?", '
            '"generate ppt at this moment", "I need a presentation", "make me a ppt", '
            '"generate word document", "create a document", "can you make a word doc?", '
            '"generate doc", "I need a word document", "create word", "make document"\n\n'
            '"journey_status" — user is asking about current execution progress/status.\n'
            '    Examples: "what\'s the status?", "how far along?", "which steps completed?"\n\n'
            '"phase_output_query" — user asks about output/results of a specific phase or step.\n'
            '    Examples: "what was the output of phase 1?", "show me step 3 results"\n\n'
            '"neither" — unclear intent, form answer, or does not match any above.\n\n'
            "─── STATE CONSTRAINTS (CRITICAL — MUST FOLLOW) ───\n\n"
            f"{state_constraints}\n\n"
            '─── ADDITIONAL RULES ───\n\n'
            'Populate "phases" and "step_ids" ONLY when intent involves execution '
            "and the user specified particular phases or steps. Otherwise leave as empty arrays.\n\n"
            "If the user expresses positive agreement or an instruction "
            "to proceed — even casually — choose the most action-oriented valid intent "
            "(approve_and_execute over approve, execute over neither).\n"
        )

    @staticmethod
    def _validate_intent_for_state(
        intent: str,
        workflow_state: str | None,
        has_execution_data: bool,
    ) -> str:
        """Post-validation: ensure LLM didn't return an invalid intent for the state.

        If the intent is invalid for the current state, falls back to 'neither'.
        """
        if not workflow_state:
            # No workflow — only new_journey, ppt_request, neither are valid
            if intent not in ("new_journey", "ppt_request", "neither"):
                logger.warning(
                    "[UNIFIED_ROUTING] LLM returned '%s' but no workflow exists — forcing 'neither'",
                    intent,
                )
                return "neither"
        elif workflow_state == "PLAN_READY":
            # No execution-query intents allowed; general is not a valid unified intent
            if intent in ("execute", "journey_status", "phase_output_query", "workflow_query", "general"):
                logger.warning(
                    "[UNIFIED_ROUTING] LLM returned '%s' but state=PLAN_READY — forcing 'neither'",
                    intent,
                )
                return "neither"
        elif workflow_state == "APPROVED" and not has_execution_data:
            # No execution-query intents if execution hasn't started; general is not valid
            if intent in ("journey_status", "phase_output_query", "workflow_query", "general"):
                logger.warning(
                    "[UNIFIED_ROUTING] LLM returned '%s' but no execution data — forcing 'neither'",
                    intent,
                )
                return "neither"
            # No approve intents — already approved
            if intent in ("approve", "approve_and_execute"):
                logger.warning(
                    "[UNIFIED_ROUTING] LLM returned '%s' but state=APPROVED — forcing 'execute'",
                    intent,
                )
                return "execute"
        elif workflow_state == "COMPLETE":
            # No planning intents for completed workflow; general is not a valid unified intent
            if intent in ("approve", "approve_and_execute", "execute", "modify", "review", "general"):
                logger.warning(
                    "[UNIFIED_ROUTING] LLM returned '%s' but state=COMPLETE — forcing 'workflow_query'",
                    intent,
                )
                return "workflow_query"
        elif workflow_state == "THINKING":
            # THINKING = plan is still being built/refined.
            # LLM correctly identifies execute/approve intent, but we override
            # to 'neither' so the journey refinement continues before execution.
            if intent in ("execute", "approve", "approve_and_execute"):
                logger.info(
                    "[UNIFIED_ROUTING] LLM returned '%s' but state=THINKING — "
                    "overriding to 'neither' (journey refinement must complete first)",
                    intent,
                )
                return "neither"

        return intent
