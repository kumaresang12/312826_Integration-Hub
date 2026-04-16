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


@dataclass
class UnifiedIntentResult:
    """Result of the unified LLM intent classifier.

    Replaces the separate plan-approval and execution-intent calls with a
    single LLM round-trip.
    """

    intent: str  # "approve", "approve_and_execute", "execute", "modify", "neither"
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)

    @property
    def is_approve(self) -> bool:
        return self.intent in ("approve", "approve_and_execute")

    @property
    def is_execute(self) -> bool:
        return self.intent in ("execute", "approve_and_execute")

    @property
    def is_modify(self) -> bool:
        return self.intent == "modify"

    def to_execution_result(self) -> "ExecutionIntentResult":
        return ExecutionIntentResult(
            should_execute=self.is_execute,
            phases=self.phases,
            step_ids=self.step_ids,
        )


class ConversationIntentDetector:
    """Detects user intents from conversation messages."""

    @staticmethod
    def _references_plan_artifacts(text_lower: str) -> bool:
        """Return True if the message references plan artifacts (step, phase, the plan).

        This is intentionally verb-agnostic: ANY action on a step/phase/plan
        ("create a step", "generate a phase", "help me add a step", etc.)
        will match, so we never need to enumerate every possible verb.
        """
        return bool(re.search(
            r"\b(steps?|phases?)\b|\b(?:the|this|our|my)\s+plan\b",
            text_lower,
        ))

    @staticmethod
    def is_new_journey_goal(text: str) -> bool:
        """Return True if the message describes a new journey/goal, not an action on an existing plan."""
        text_lower = text.lower()
        word_count = len(text_lower.split())

        # ── Guard: plan-artifact references ────────────────────────────
        # If the message mentions plan artifacts (step, phase, the plan)
        # it's operating on the existing plan — regardless of verb used.
        # Catches "create a step", "generate a phase", "help me add a
        # step", etc. without needing to enumerate every possible verb.
        if ConversationIntentDetector._references_plan_artifacts(text_lower):
            return False

        # ── Polite-prefix / "new thing" patterns ──────────────────────
        _NEW_GOAL_PATTERN = (
            r"(?:i\s+want\s+to|i\s+need\s+to|i(?:'d| would)\s+like\s+to"
            r"|help\s+me|can\s+you|could\s+you"
            r"|new\s+(?:product|project|service|app|application|platform"
            r"|business|initiative|journey|idea|venture|startup|company))"
        )
        if re.search(_NEW_GOAL_PATTERN, text_lower) and word_count > 6:
            return True

        # ── Long descriptive message heuristic ────────────────────────
        # A sufficiently long message (>15 words) that doesn't reference
        # plan artifacts (already checked above) and doesn't contain
        # workflow-action keywords is very likely a new goal description
        # — regardless of how it starts (imperative verbs, etc.).
        _WORKFLOW_ACTION = r"\b(execute|approve|reject|review|proceed|confirm)\b"
        if word_count > 15 and not re.search(_WORKFLOW_ACTION, text_lower):
            return True

        return False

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

    # ── Unified intent classifier ──────────────────────────────────────────
    # Single LLM call replaces the separate plan-approval + execution-intent
    # calls, cutting classification latency by ~66%.

    async def classify_intent(
        self,
        request: ChatCompletionRequest,
        tenant_config=None,
        workflow_state: str | None = None,
    ) -> UnifiedIntentResult:
        """Classify the user's intent in a single LLM call.

        Returns a UnifiedIntentResult with intent being one of:
        ``approve``, ``approve_and_execute``, ``execute``, ``modify``, ``neither``.

        ``workflow_state`` (e.g. "PLAN_READY", "APPROVED") is passed as context
        so the LLM understands which intents are relevant for the current stage.
        """
        if not request.messages:
            return UnifiedIntentResult(intent="neither")

        last_user_msg = None
        last_assistant_msg = None
        for msg in reversed(request.messages):
            if msg.role == "user" and last_user_msg is None:
                last_user_msg = (msg.content or "").strip()
            elif msg.role == "assistant" and last_assistant_msg is None:
                last_assistant_msg = (msg.content or "").strip()
            if last_user_msg is not None and last_assistant_msg is not None:
                break

        if not last_user_msg:
            return UnifiedIntentResult(intent="neither")

        text_lower = last_user_msg.lower()

        # ── Deterministic early-exits (structured UI responses) ─────────────
        if "chat session" in text_lower or "as a project" in text_lower:
            return UnifiedIntentResult(intent="neither")

        _FORM_FIELD_LABELS = (
            "industry",
            "client",
            "organisation",
            "organization",
            "constraint",
            "storage class",
            "cloud provider",
            "primary goal",
            "question",
        )
        _colon_pos = text_lower.find(":")
        if _colon_pos > 0:
            _label = text_lower[:_colon_pos].strip()
            if any(lbl in _label for lbl in _FORM_FIELD_LABELS):
                return UnifiedIntentResult(intent="neither")

        # ── Detect new journey/goal requests ──────────────────────────────
        # Long messages describing a new product/project/initiative should
        # NOT be classified as execution/approval of an existing workflow —
        # regardless of stray keywords like "launch" or "start".
        if self.is_new_journey_goal(last_user_msg):
            logger.info(
                "[UNIFIED_INTENT] New journey goal detected, returning neither "
                "(workflow_state=%s)",
                workflow_state,
            )
            return UnifiedIntentResult(intent="neither")

        # ── Deterministic gate: PLAN_READY ────────────────────────────────
        # At PLAN_READY the user is answering "Would you like to add or
        # modify the steps?"  Only explicit modification keywords mean
        # "modify"; everything else ("no", "looks good", "proceed", …)
        # is treated as plan approval — no LLM call needed.
        if workflow_state == "PLAN_READY":
            _MODIFY_PATTERN = (
                r"\b(add|remove|delete|modify|change|adjust|merge|split"
                r"|reorder|replace|edit|update|revise|tweak|rework|redo"
                r"|step\s+\d|phase\s+\d)\b"
            )
            # Include common typos: exeute, excute, execcute, executee, execut, exicute, exucute
            _EXECUTE_PATTERN = (
                r"\b(execute|exeute|excute|execcute|executee|execut|exicute|exucute"
                r"|run|start|launch|go\s+ahead|ship\s+it)\b"
            )
            if re.search(_MODIFY_PATTERN, text_lower):
                logger.info("[UNIFIED_INTENT] PLAN_READY deterministic: modify")
                return UnifiedIntentResult(intent="modify")
            # Artifact-aware: if the message references plan artifacts
            # (step, phase, the plan) without execute keywords, treat as
            # modify — catches ANY verb ("edit a step", "rephrase phase 2",
            # "I want to update the plan", etc.) without hardcoding verbs.
            if self._references_plan_artifacts(text_lower) and not re.search(
                _EXECUTE_PATTERN, text_lower
            ):
                logger.info(
                    "[UNIFIED_INTENT] PLAN_READY deterministic: modify "
                    "(artifact reference without execute keywords)"
                )
                return UnifiedIntentResult(intent="modify")
            if re.search(_EXECUTE_PATTERN, text_lower):
                logger.info(
                    "[UNIFIED_INTENT] PLAN_READY deterministic: approve_and_execute"
                )
                return UnifiedIntentResult(intent="approve_and_execute")
            logger.info(
                "[UNIFIED_INTENT] PLAN_READY deterministic: approve (no modify words)"
            )
            return UnifiedIntentResult(intent="approve")

        # ── Deterministic gate: APPROVED ──────────────────────────────────
        # At APPROVED the user is answering the Review Gate ("… review step
        # by step, execute the plan, or … final amendments?").  Execution
        # and amendment keywords are handled deterministically; only truly
        # ambiguous messages fall through to the LLM.
        if workflow_state == "APPROVED":
            # Include common typos: exeute, excute, execcute, executee, execut, exicute, exucute
            # NOTE: `go` uses a negative lookahead (?!-) to avoid matching
            # hyphenated compounds like "go-to-market".
            _EXEC_PATTERN = (
                r"\b(execute|exeute|excute|execcute|executee|execut|exicute|exucute"
                r"|run|start|launch|proceed|go\s+ahead|go(?!-)|yes|ship\s+it)\b"
            )
            _REVIEW_PATTERN = (
                r"\b(review|step\s+by\s+step|walk\s+me\s+through|walk\s+through)\b"
            )
            _AMEND_PATTERN = (
                r"\b(add|remove|delete|modify|change|adjust|amend|amendment"
                r"|edit|update|revise|tweak|rework|redo)\b"
            )
            if re.search(_EXEC_PATTERN, text_lower) and not re.search(
                _AMEND_PATTERN, text_lower
            ):
                logger.info("[UNIFIED_INTENT] APPROVED deterministic: execute")
                return UnifiedIntentResult(intent="execute")
            if re.search(_REVIEW_PATTERN, text_lower):
                logger.info("[UNIFIED_INTENT] APPROVED deterministic: neither (review)")
                return UnifiedIntentResult(intent="neither")
            if re.search(_AMEND_PATTERN, text_lower):
                logger.info("[UNIFIED_INTENT] APPROVED deterministic: modify")
                return UnifiedIntentResult(intent="modify")
            # Artifact-aware: plan artifact reference without execute/review
            # keywords → modification intent, regardless of verb used.
            if self._references_plan_artifacts(text_lower):
                logger.info(
                    "[UNIFIED_INTENT] APPROVED deterministic: modify "
                    "(artifact reference without execute/review keywords)"
                )
                return UnifiedIntentResult(intent="modify")
            # Truly ambiguous — fall through to LLM classification below

        # ── LLM classification (single call) ────────────────────────────────
        if tenant_config:
            try:
                state_hint = (
                    f"The workflow is currently in {workflow_state} state. "
                    if workflow_state
                    else ""
                )
                _classifier_req = ChatCompletionRequest(
                    model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                    messages=[
                        ChatMessage(
                            role="system",
                            content=(
                                "You classify a user's message about a journey/workflow plan.\n"
                                "Reply with ONLY a compact JSON object — no extra text, no markdown fences.\n\n"
                                "IMPORTANT: Focus on the USER'S INTENT, not exact spelling. Users often make typos.\n"
                                "Interpret misspellings like 'exeute', 'excute', 'exicute', 'exucute', 'execut' as 'execute'.\n"
                                "Understand the semantic meaning behind the message, not the literal words.\n\n"
                                "JSON schema:\n"
                                '{"intent": "<value>", "phases": [], "step_ids": []}\n\n'
                                "Possible intent values:\n"
                                '"approve" — user approves/agrees with the plan but is not explicitly asking to run it yet.\n'
                                '    Examples: "looks good", "approved", "lgtm", "I agree", "that works"\n'
                                '"approve_and_execute" — user approves AND wants to run it right now.\n'
                                '    Examples: "execute", "exeute", "excute the plan", "run it", "let\'s go", "ship it",\n'
                                '    "proceed", "go ahead", "start execution", "yes run all steps"\n'
                                '"execute" — user wants to run an already-approved workflow.\n'
                                '    Examples: "execute", "exeute", "run", "go", "start", "yes"\n'
                                '"modify" — user wants to change the plan.\n'
                                '    Examples: "add a step", "remove phase 3", "change the order"\n'
                                '"neither" — question, greeting, or unclear intent.\n\n'
                                f"{state_hint}"
                                'Populate "phases" and "step_ids" ONLY when intent involves execution '
                                "and the user specified particular phases or steps. Otherwise leave "
                                "both as empty arrays.\n\n"
                                "IMPORTANT: If the user expresses positive agreement or an instruction "
                                "to proceed — even casually — choose approve_and_execute over approve."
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
                _connector = MCPConnector(
                    tenant_config=tenant_config,
                    include_mcp_tools=False,
                )
                _resp = await _connector.chat_completion(_classifier_req)
                if _resp and _resp.choices:
                    raw = (_resp.choices[0].message.content or "").strip()
                    if raw.startswith("```"):
                        raw = re.sub(r"^```[a-z]*\n?", "", raw)
                        raw = raw.rstrip("`").strip()
                    parsed = json.loads(raw)
                    intent = parsed.get("intent", "neither")
                    _valid = {
                        "approve",
                        "approve_and_execute",
                        "execute",
                        "modify",
                        "neither",
                    }
                    if intent not in _valid:
                        intent = "neither"
                    phases = [str(p) for p in (parsed.get("phases") or [])]
                    step_ids = [str(s) for s in (parsed.get("step_ids") or [])]
                    logger.info(
                        "[UNIFIED_INTENT] LLM classified: %s (phases=%r, step_ids=%r)",
                        intent,
                        phases,
                        step_ids,
                    )
                    return UnifiedIntentResult(
                        intent=intent, phases=phases, step_ids=step_ids
                    )
            except Exception as _e:
                logger.warning(
                    "[UNIFIED_INTENT] LLM classification failed — falling back to safety net: %s",
                    _e,
                )

        # ── Slim safety-net fallback (LLM unavailable) ──────────────────────
        _tokens = set(re.findall(r"[a-z0-9_']+", text_lower))
        # Include common typos for execute
        _EXECUTE_WORDS = {
            "execute",
            "exeute",
            "excute",
            "execcute",
            "executee",
            "execut",
            "exicute",
            "exucute",
            "run",
            "start",
            "launch",
            "proceed",
            "go",
        }
        _APPROVE_WORDS = {"yes", "ok", "okay", "approved", "confirm", "lgtm"}
        _REJECT_WORDS = {"no", "reject", "stop", "deny"}
        _MODIFY_WORDS = {"add", "remove", "change", "modify", "replace", "delete"}

        has_execute = bool(_tokens & _EXECUTE_WORDS)
        has_approve = bool(_tokens & _APPROVE_WORDS)
        has_reject = bool(_tokens & _REJECT_WORDS)
        has_modify = bool(_tokens & _MODIFY_WORDS)

        if has_modify and not has_execute:
            logger.info("[UNIFIED_INTENT] Safety-net fallback: modify")
            return UnifiedIntentResult(intent="modify")
        if has_execute or (has_approve and not has_reject):
            logger.info("[UNIFIED_INTENT] Safety-net fallback: approve_and_execute")
            return UnifiedIntentResult(intent="approve_and_execute")
        if has_reject:
            logger.info("[UNIFIED_INTENT] Safety-net fallback: modify (rejection)")
            return UnifiedIntentResult(intent="modify")

        return UnifiedIntentResult(intent="neither")

    # ── Legacy wrappers (delegate to unified classifier) ────────────────────
    # These preserve backward compatibility for callers that still use the
    # old separate methods.

    async def detect_plan_approval_intent(
        self, request: ChatCompletionRequest, tenant_config=None
    ) -> str | None:
        """Classify whether the last user message means approve, request_changes, or neither.

        Delegates to the unified classifier.
        """
        result = await self.classify_intent(
            request, tenant_config, workflow_state="PLAN_READY"
        )
        if result.is_approve:
            return "approve"
        if result.is_modify:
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
        """Detect execution intent. Delegates to the unified classifier.

        Returns an ExecutionIntentResult (should_execute, phases, step_ids).
        """
        result = await self.classify_intent(
            request, tenant_config, workflow_state="APPROVED"
        )
        return result.to_execution_result()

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

        # ── Slim safety-net fallback (LLM unavailable or call failed) ────────
        msg = message.lower().strip()
        _tokens = set(re.findall(r"[a-z0-9_']+", msg))
        _APPROVE = {"yes", "approved", "approve", "lgtm", "proceed", "confirm", "ok"}
        _REJECT = {"no", "reject", "stop", "deny", "block"}
        if _tokens & _APPROVE:
            logger.info("[HITL_INTENT] Safety-net fallback: approved")
            return {"decision": "approved", "comment": message.strip()}
        if _tokens & _REJECT:
            logger.info("[HITL_INTENT] Safety-net fallback: rejected")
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
