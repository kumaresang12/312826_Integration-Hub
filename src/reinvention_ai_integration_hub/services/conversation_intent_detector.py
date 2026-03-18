"""
Conversation Intent Detector
Detects user intents from chat messages: plan approval, execution, PPT generation,
explore journey, and journey approach selection.

Extracted from JourneyBuilderService for single responsibility.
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


@dataclass
class ExecutionIntentResult:
    """Result of LLM-based execution intent classification."""

    should_execute: bool
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)


class ConversationIntentDetector:
    """Detects user intents from conversation messages."""

    def detect_ppt_response(self, request: ChatCompletionRequest) -> str | None:
        """Detect a GeneratePPT response. Returns 'yes', 'no', or None."""
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None
        text = last_user.content.strip().lower()
        # JSON form option values: "0" = yes, "1" = no
        if text in ("0", "yes, generate ppt"):
            return "yes"
        if text in ("1", "no, thank you"):
            return "no"
        # Legacy BUTTON_GROUP format (backward compatibility)
        if text in ("generate p p t: yes", "generateppt: yes", "generate ppt: yes"):
            return "yes"
        if text in ("generate p p t: no", "generateppt: no", "generate ppt: no"):
            return "no"
        return None

    def detect_explore_journey_response(
        self, request: ChatCompletionRequest
    ) -> str | None:
        """Detect an ExploreJourney response. Returns 'yes', 'no', or None."""
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None
        text = last_user.content.strip().lower()
        # JSON form option values: "0" = yes, "1" = no
        if text in ("0", "yes, start new journey"):
            return "yes"
        if text in ("1", "no, i'm done"):
            return "no"
        # Legacy BUTTON_GROUP format (backward compatibility)
        if text in (
            "explore journey: yes",
            "explorejourney: yes",
        ):
            return "yes"
        if text in ("explore journey: no", "explorejourney: no"):
            return "no"
        return None

    async def detect_plan_approval_intent(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Use LLM to classify whether the last user message means approve, request_changes, or neither."""
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None
        text = last_user.content.strip()
        text_lower = text.lower()

        # Session-choice responses are never plan approval.
        if "chat session" in text_lower or "as a project" in text_lower:
            return None

        # Form field responses (e.g. "Storage Class: Yes") are not approval.
        _APPROVAL_FIELD_LABELS = (
            "plan approval",
            "approval",
            "plan action",
            "review action",
        )
        _colon_pos = text_lower.find(":")
        if _colon_pos > 0:
            _label = text_lower[:_colon_pos].strip()
            if not any(_lbl in _label for _lbl in _APPROVAL_FIELD_LABELS):
                return None

        # ── LLM-based intent classification ──────────────────────────────────
        # Ask the LLM for ambiguous messages where keyword fast-path didn't match.
        if tenant_config:
            try:
                _classifier_req = ChatCompletionRequest(
                    model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                    messages=[
                        ChatMessage(
                            role="system",
                            content=(
                                "You are classifying a user's response to an AI-generated plan they were shown.\n"
                                "Reply with ONLY one letter — nothing else.\n\n"
                                "A — user is happy with the plan and wants to proceed/execute it.\n"
                                "    Examples: 'great', 'perfect', 'yes', 'approved', 'proceed', 'execute',\n"
                                "    'that works', 'I agree', 'go for it', 'let's do it', 'ok let's go'\n"
                                "B — user explicitly wants to change, modify, add, or remove something from the plan.\n"
                                "    Examples: 'add a security step', 'remove step 3', 'change the timeline',\n"
                                "    'I want to modify phase 2', 'can we add X?', 'replace step 4'\n"
                                "C — message is unrelated to approving or changing the plan.\n"
                                "    Examples: 'what does step 2 mean?', 'hello', 'how long will this take?'\n\n"
                                "IMPORTANT: If the user expresses positivity, excitement, or agreement — even casually — choose A."
                            ),
                        ),
                        ChatMessage(
                            role="user",
                            content=f'User message: "{text}"',
                        ),
                    ],
                    temperature=0.0,
                    max_tokens=5,
                    stream=False,
                )
                _connector = MCPConnector(
                    tenant_config=tenant_config,
                    include_mcp_tools=False,  # classifier only outputs A/B/C — tools waste tokens
                )
                _resp = await _connector.chat_completion(_classifier_req)
                if _resp and _resp.choices:
                    _letter = (
                        (_resp.choices[0].message.content or "").strip().upper()[:1]
                    )
                    if _letter == "A":
                        logger.info("[APPROVAL_INTENT] LLM classified: approve")
                        return "approve"
                    if _letter == "B":
                        logger.info("[APPROVAL_INTENT] LLM classified: request_changes")
                        return "request_changes"
                    logger.info("[APPROVAL_INTENT] LLM classified: neither (C)")
                    return None
            except Exception as _e:
                logger.warning(
                    "[APPROVAL_INTENT] LLM classification failed, falling back to keywords: %s",
                    _e,
                )

        # ── Keyword fallback (if LLM call fails / no tenant_config) ──────────

        tokens = set(re.findall(r"[a-z0-9_']+", text))
        modification_markers = {
            "add",
            "remove",
            "delete",
            "modify",
            "change",
            "adjust",
            "merge",
            "split",
            "reorder",
            "replace",
            "step",
            "steps",
            "phase",
            "phases",
            "include",
        }

        APPROVE_WORDS = {
            "approve",
            "approved",
            "yes",
            "yeah",
            "yep",
            "yup",
            "ok",
            "okay",
            "confirmed",
            "confirm",
            "proceed",
            "submit",
            "accept",
            "accepted",
            "lgtm",
            "agreed",
        }
        APPROVE_PHRASES = (
            "looks good",
            "go ahead",
            "all good",
            "sounds good",
            "good to go",
            "move forward",
            "move ahead",
            "let's go",
            "lets go",
            "ship it",
        )

        # Soft rejections — ask what to change, keep plan in PLAN_READY
        SOFT_REJECT_WORDS = {
            "reject",
            "rejected",
            "no",
            "nope",
            "deny",
            "decline",
            "revise",
            "modify",
            "change",
            "adjust",
            "redo",
            "rethink",
        }
        SOFT_REJECT_PHRASES = (
            "not right",
            "doesn't look right",
            "need changes",
            "make changes",
            "want changes",
            "change it",
            "start over",
            "try again",
            "not approved",
            "do not approve",
        )

        # Handle metadata-style messages from button forms, e.g.
        # "Plan Approval: approve" / "Approval: go ahead"
        _approval_match = re.search(
            r"\b(plan\s*approval|approval|plan\s*action|review\s*action)\b\s*:\s*([a-z\s]+)",
            text,
        )
        if _approval_match:
            _value = _approval_match.group(2).strip()
            if (
                _value in APPROVE_WORDS
                or any(p in _value for p in APPROVE_PHRASES)
                or any(k in _value for k in ("approve", "proceed", "go ahead"))
            ):
                return "approve"
            if (
                _value in SOFT_REJECT_WORDS
                or any(p in _value for p in SOFT_REJECT_PHRASES)
                or any(k in _value for k in ("reject", "change", "modify", "revise"))
            ):
                return "request_changes"

        if (tokens & modification_markers) and (
            (tokens & APPROVE_WORDS)
            or (tokens & SOFT_REJECT_WORDS)
            or any(p in text for p in APPROVE_PHRASES)
            or any(p in text for p in SOFT_REJECT_PHRASES)
        ):
            return "request_changes"

        if (tokens & APPROVE_WORDS) or any(p in text for p in APPROVE_PHRASES):
            return "approve"
        if (tokens & SOFT_REJECT_WORDS) or any(p in text for p in SOFT_REJECT_PHRASES):
            return "request_changes"
        return None

    def detect_completed_execution_in_context(
        self, request: ChatCompletionRequest
    ) -> bool:
        """
        Returns True when the conversation history already contains evidence of a completed
        journey execution — i.e. an assistant message that carries execution output markers.
        Used to block automatic new-plan creation after a journey has run.
        """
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

    async def detect_execution_intent(
        self, request: ChatCompletionRequest, tenant_config
    ) -> "ExecutionIntentResult":
        """
        Detect execution intent via LLM classification.

        Asks the configured CHAT_MODEL whether the user's message — in the context
        of the assistant's last reply — means they want to execute, modify, or
        neither. Also extracts any phase/step selection from the same call.

        Returns an ExecutionIntentResult (should_execute, phases, step_ids).
        Defaults to should_execute=False on any LLM failure to avoid accidental
        execution.
        """
        if not request.messages:
            return ExecutionIntentResult(should_execute=False)

        # Gather context: last user and last assistant messages
        last_user_msg = None
        last_assistant_msg = None
        for msg in reversed(request.messages):
            if msg.role == "user" and last_user_msg is None:
                last_user_msg = msg.content or ""
            elif msg.role == "assistant" and last_assistant_msg is None:
                last_assistant_msg = msg.content or ""
            if last_user_msg is not None and last_assistant_msg is not None:
                break

        if not last_user_msg or not last_user_msg.strip():
            return ExecutionIntentResult(should_execute=False)

        if not tenant_config:
            logger.warning(
                "[EXECUTION_INTENT] No tenant_config available — cannot classify intent, skipping execution"
            )
            return ExecutionIntentResult(should_execute=False)

        try:
            _classifier_req = ChatCompletionRequest(
                model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                messages=[
                    ChatMessage(
                        role="system",
                        content=(
                            "You are classifying a user's message to determine their intent "
                            "regarding executing a journey/workflow plan.\n"
                            "Reply with ONLY a compact JSON object — no extra text, no markdown fences.\n\n"
                            "JSON schema:\n"
                            '{"intent": "execute"|"modify"|"neither", "phases": ["Phase 1", ...], "step_ids": ["Step: 3", ...]}\n\n'
                            '"execute" — user wants to run the workflow/journey (e.g. "yes", "go ahead", '
                            '"lgtm", "looks good", "ship it", "run it", "let\'s do it", "proceed", '
                            '"execute phase 2", "run all steps", "sounds good let\'s go").\n'
                            '"modify" — user wants to change the plan (e.g. "add a step", "remove phase 3", '
                            '"change the order", "can we swap steps 2 and 3?").\n'
                            '"neither" — user is asking a question, chatting, or their intent is unclear.\n\n'
                            'Populate "phases" and "step_ids" ONLY when intent is "execute" and the user '
                            'specified particular phases or steps to run (e.g. "execute phase 1 and 3", '
                            '"run steps 2 and 4"). Leave both as empty arrays when running everything.\n\n'
                            "IMPORTANT: If the user expresses any positive agreement or instruction to "
                            'proceed — even casually — choose "execute".'
                        ),
                    ),
                    ChatMessage(
                        role="user",
                        content=(
                            f'Assistant\'s last message (context): "{(last_assistant_msg or "")[:500]}"\n\n'
                            f'User\'s message: "{last_user_msg}"'
                        ),
                    ),
                ],
                temperature=0.0,
                max_tokens=80,
                stream=False,
            )
            _connector = MCPConnector(tenant_config=tenant_config)
            _resp = await _connector.chat_completion(_classifier_req)
            if _resp and _resp.choices:
                raw = (_resp.choices[0].message.content or "").strip()
                # Strip markdown fences if the model adds them despite instructions
                if raw.startswith("```"):
                    raw = re.sub(r"^```[a-z]*\n?", "", raw)
                    raw = raw.rstrip("`").strip()
                parsed = json.loads(raw)
                intent = parsed.get("intent", "neither")
                if intent == "execute":
                    phases = [str(p) for p in (parsed.get("phases") or [])]
                    step_ids = [str(s) for s in (parsed.get("step_ids") or [])]
                    logger.info(
                        "[EXECUTION_INTENT] LLM classified: execute (phases=%r, step_ids=%r)",
                        phases,
                        step_ids,
                    )
                    return ExecutionIntentResult(
                        should_execute=True, phases=phases, step_ids=step_ids
                    )
                logger.info(
                    "[EXECUTION_INTENT] LLM classified: %s — not triggering execution",
                    intent,
                )
        except Exception as _e:
            logger.warning(
                "[EXECUTION_INTENT] LLM classification failed — defaulting to no-execute: %s",
                _e,
            )

        return ExecutionIntentResult(should_execute=False)

    async def detect_step_decision_intent(
        self, message: str, tenant_config=None
    ) -> dict | None:
        """
        Detect if a user message is approving or rejecting a paused HITL step.

        Uses LLM classification first; falls back to regex patterns if the LLM
        call fails or is unavailable.

        Only called when the workflow is confirmed paused with
        ``awaiting_approval_for`` set — the caller is responsible for that guard.

        Args:
            message: User message
            tenant_config: Tenant configuration for LLM access

        Returns:
            {"decision": "approved"|"rejected", "comment": str} or None
        """
        if not message or not message.strip():
            return None

        if tenant_config:
            try:
                _classifier_req = ChatCompletionRequest(
                    model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                    messages=[
                        ChatMessage(
                            role="system",
                            content=(
                                "A workflow step has been paused for human approval.\n"
                                "Classify the user's message. Reply with ONLY one word — nothing else.\n\n"
                                "approved — user approves or agrees "
                                "(e.g. 'yes', 'lgtm', 'looks good', 'go ahead', 'ship it', "
                                "'proceed', 'confirm', 'approved', 'sounds good').\n"
                                "rejected — user rejects or declines "
                                "(e.g. 'no', 'reject', 'stop', 'don't proceed', 'deny', "
                                "'block', 'not ok', 'hold on').\n"
                                "neither — message is a question, comment, or clearly unrelated."
                            ),
                        ),
                        ChatMessage(role="user", content=message),
                    ],
                    temperature=0.0,
                    max_tokens=5,
                    stream=False,
                )
                _connector = MCPConnector(tenant_config=tenant_config)
                _resp = await _connector.chat_completion(_classifier_req)
                if _resp and _resp.choices:
                    word = (_resp.choices[0].message.content or "").strip().lower()
                    if word == "approved":
                        logger.info("[HITL_INTENT] LLM classified: approved")
                        return {"decision": "approved", "comment": message.strip()}
                    if word == "rejected":
                        logger.info("[HITL_INTENT] LLM classified: rejected")
                        return {"decision": "rejected", "comment": message.strip()}
                    logger.info("[HITL_INTENT] LLM classified: neither")
                    return None
            except Exception as _e:
                logger.warning(
                    "[HITL_INTENT] LLM classification failed — falling back to regex: %s",
                    _e,
                )

        # ── Regex fallback (LLM unavailable or call failed) ───────────────────
        msg = message.lower().strip()
        approval_patterns = [
            r"\bapprove[d]?\b",
            r"\blgtm\b",
            r"\blooks?\s+good\b",
            r"\bship\s+it\b",
            r"\bgo\s+ahead\b",
            r"\byes\b",
            r"\bproceed\b",
            r"\bconfirm(?:ed)?\b",
        ]
        rejection_patterns = [
            r"\breject(?:ed)?\b",
            r"\bdeny\b",
            r"\bdenied\b",
            r"\bno\b",
            r"\bstop\b",
            r"\bdon'?t\s+proceed\b",
            r"\bblock\b",
            r"\bnot\s+ok(?:ay)?\b",
        ]
        for pattern in approval_patterns:
            if re.search(pattern, msg):
                logger.info("[HITL_INTENT] Regex fallback: approved")
                return {"decision": "approved", "comment": message.strip()}
        for pattern in rejection_patterns:
            if re.search(pattern, msg):
                logger.info("[HITL_INTENT] Regex fallback: rejected")
                return {"decision": "rejected", "comment": message.strip()}
        return None

    def is_journey_approach_selection(self, request: ChatCompletionRequest) -> bool:
        """
        Detect if the latest message is a Journey Approach form submission.

        Returns True only when user has submitted the Journey Approach form,
        not for regular conversation messages.
        """
        if not request.messages or len(request.messages) == 0:
            return False

        # Get the latest user message
        latest_msg = None
        for msg in reversed(request.messages):
            if msg.role == "user":
                latest_msg = msg
                break

        if not latest_msg or not latest_msg.content:
            return False

        content = latest_msg.content.lower()

        # Check for Journey Approach keywords that indicate form submission
        journey_approach_indicators = [
            "journey approach:",
            "adapt existing journey",
            "create new journey from scratch",
            "methodone",
        ]

        # Must have Journey Approach AND be relatively short (form submission, not long conversation)
        has_journey_approach = any(
            indicator in content for indicator in journey_approach_indicators
        )
        is_form_length = len(content) < 500  # Form submissions are typically short

        return has_journey_approach and is_form_length
