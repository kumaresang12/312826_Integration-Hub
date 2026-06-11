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

    intent: str  # "approve_and_execute", "approve", "modify", "use_version", "configure_adaptive_agent", "neither"
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)
    version_number: int | None = None  # populated when intent == "use_version"
    adaptive_agent_config: dict | None = None  # populated when intent == "configure_adaptive_agent"

    @property
    def is_approve(self) -> bool:
        # 'approve' alone is treated the same as 'approve_and_execute' — always execute.
        return self.intent in ("approve", "approve_and_execute")

    @property
    def is_execute(self) -> bool:
        # Alias of is_approve — 'execute' is no longer a distinct LLM output; all
        # execution signals are collapsed into 'approve_and_execute'.
        return self.is_approve

    @property
    def is_modify(self) -> bool:
        return self.intent == "modify"

    @property
    def is_use_version(self) -> bool:
        return self.intent == "use_version"

    @property
    def is_pause(self) -> bool:
        return self.intent == "pause_execution"

    @property
    def is_resume(self) -> bool:
        return self.intent == "resume_execution"

    @property
    def is_configure_adaptive_agent(self) -> bool:
        return self.intent == "configure_adaptive_agent"

    def to_execution_result(self) -> "ExecutionIntentResult":
        return ExecutionIntentResult(
            should_execute=self.is_approve,
            phases=self.phases,
            step_ids=self.step_ids,
        )


class ConversationIntentDetector:
    """Detects user intents from conversation messages."""

    def detect_ppt_response(self, request: ChatCompletionRequest) -> str | None:
        """Detect a GeneratePPT response. Returns 'yes', 'no', or None.

        Context-aware: for the ambiguous numeric options ("0"/"1") the last
        assistant message must have asked the PPT question (contains "presentation
        deck") and must NOT have moved on to the explore-journey question yet
        (which also contains "presentation" in its ack text).  Unambiguous labels
        like "yes, generate ppt" always match regardless of context.
        """
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None
        text = last_user.content.strip().lower()

        # Unambiguous full-text labels — always match.
        if text == "yes, generate ppt":
            return "yes"
        if text == "no, thank you":
            return "no"
        # Legacy BUTTON_GROUP format (backward compatibility)
        if text in ("generate p p t: yes", "generateppt: yes", "generate ppt: yes"):
            return "yes"
        if text in ("generate p p t: no", "generateppt: no", "generate ppt: no"):
            return "no"

        # Numeric options ("0"/"1") are ambiguous — gate on context.
        if text in ("0", "1"):
            last_asst = next(
                (m for m in reversed(request.messages) if m.role == "assistant"), None
            )
            asst_text = (last_asst.content or "").lower() if last_asst else ""
            _ppt_asked = "presentation deck" in asst_text
            # Once the explore-journey question is shown the assistant message
            # contains "explore another journey" — at that point "0"/"1" belong
            # to the explore handler, not here.
            _explore_shown = "explore another journey" in asst_text
            if _ppt_asked and not _explore_shown:
                return "yes" if text == "0" else "no"
            return None

        return None

    def detect_explore_journey_response(
        self, request: ChatCompletionRequest
    ) -> str | None:
        """Detect an ExploreJourney response. Returns 'yes', 'no', or None.

        Context-aware: for the ambiguous numeric options ("0"/"1") the last
        assistant message must contain "explore another journey".  Unambiguous
        labels always match regardless of context.
        """
        if not request.messages:
            return None
        last_user = next(
            (m for m in reversed(request.messages) if m.role == "user"), None
        )
        if not last_user or not last_user.content:
            return None
        text = last_user.content.strip().lower()

        # Unambiguous full-text labels — always match.
        if text == "yes, start new journey":
            return "yes"
        if text == "no, i'm done":
            return "no"
        # Legacy BUTTON_GROUP format (backward compatibility)
        if text in (
            "explore journey: yes",
            "explorejourney: yes",
        ):
            return "yes"
        if text in ("explore journey: no", "explorejourney: no"):
            return "no"

        # Numeric options ("0"/"1") are ambiguous — gate on context.
        if text in ("0", "1"):
            last_asst = next(
                (m for m in reversed(request.messages) if m.role == "assistant"), None
            )
            asst_text = (last_asst.content or "").lower() if last_asst else ""
            if "explore another journey" in asst_text:
                return "yes" if text == "0" else "no"
            return None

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
            logger.info(
                "[UNIFIED_INTENT] Empty user message — returning intent='neither'"
            )
            return UnifiedIntentResult(intent="neither")

        text_lower = last_user_msg.lower()
        logger.info(
            "[UNIFIED_INTENT] classify_intent called — workflow_state=%s, user_msg=%r (first 100 chars)",
            workflow_state,
            last_user_msg[:100],
        )

        # ── Early detection: CONFIGURE_ADAPTIVE_AGENT command ──────────────
        if "CONFIGURE_ADAPTIVE_AGENT" in last_user_msg:
            logger.info(
                "[UNIFIED_INTENT] Detected CONFIGURE_ADAPTIVE_AGENT command"
            )
            # Extract the JSON config from the message
            adaptive_config = None
            try:
                # Try to parse JSON from the message after the command
                import json as json_module
                json_start = last_user_msg.find("{")
                if json_start != -1:
                    json_str = last_user_msg[json_start:]
                    # Try to find matching closing brace
                    adaptive_config = json_module.loads(json_str)
                    logger.info(
                        "[UNIFIED_INTENT] Parsed adaptive agent config: %s keys",
                        len(adaptive_config) if adaptive_config else 0,
                    )
            except Exception as e:
                logger.warning(
                    "[UNIFIED_INTENT] Failed to parse adaptive agent config: %s",
                    e,
                )
            return UnifiedIntentResult(
                intent="configure_adaptive_agent",
                adaptive_agent_config=adaptive_config,
            )

        # ── Pre-LLM: structured Canvas action intercept ──────────────────────
        # The Canvas UI sends structured JSON for button-triggered actions such
        # as the "Run" / "Re-run" button: {"action":"execute_workflow",...}.
        # The LLM misclassifies these as "use_version" when it sees "plan_version"
        # in the payload.  Intercept here before the LLM call.
        try:
            _action_json = json.loads(last_user_msg)
            if isinstance(_action_json, dict) and _action_json.get("action") == "execute_workflow":
                _phases = [str(p) for p in (_action_json.get("phases") or [])]
                _step_ids = [str(s) for s in (_action_json.get("step_ids") or [])]
                logger.info(
                    "[UNIFIED_INTENT] Canvas execute_workflow action intercepted — "
                    "returning approve_and_execute (phases=%r, step_ids=%r)",
                    _phases,
                    _step_ids,
                )
                return UnifiedIntentResult(
                    intent="approve_and_execute",
                    phases=_phases,
                    step_ids=_step_ids,
                )
        except (json.JSONDecodeError, ValueError):
            pass
        # ── End Canvas action intercept ──────────────────────────────────────

        # ── LLM classification (single call) ────────────────────────────────
        logger.info(
            "[UNIFIED_INTENT] Attempting LLM classification (tenant_config=%s)",
            "present" if tenant_config else "None",
        )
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
                                "Interpret misspellings like 'exeute', 'excute', 'exicute', 'exucute', 'execut' as approve_and_execute.\n"
                                "Understand the semantic meaning behind the message, not the literal words.\n\n"
                                "JSON schema:\n"
                                '{"intent": "<value>", "phases": [], "step_ids": []}\n\n'
                                "Possible intent values:\n"
                                '"approve_and_execute" — user agrees with the plan OR signals execution (regardless of workflow state).\n'
                                '    Treat ALL of these as approve_and_execute: "looks good", "approved", "lgtm",\n'
                                '    "I agree", "that works", "sounds good", "great", "perfect", "yes", "ok",\n'
                                '    "okay", "execute", "run it", "let\'s go", "ship it", "proceed", "go ahead",\n'
                                '    "go execute", "run", "go", "start", "launch",\n'
                                '    "restart", "restart execution",\n'
                                '    "can u restart", "can you restart", "re-run", "rerun", "run again".\n'
                                '    NOTE: "resume", "resume execution", "resume workflow" are NOT approve_and_execute —\n'
                                '    they are handled as execution control signals before this classifier runs.\n'
                                '    When in doubt, always choose approve_and_execute.\n'
                                '"approve" — ONLY use this if the user acknowledges without any positive agreement.\n'
                                '    Examples: "noted", "I see", "understood" (extremely rare — default to approve_and_execute).\n'
                                '"modify" — user wants to change the plan.\n'
                                '    Examples: "add a step", "remove phase 3", "change the order"\n'
                                '"use_version" — user wants to use / run / go back to a previous plan version.\n'
                                '    Examples: "run the older one", "use v1", "go back to the previous plan",\n'
                                '    "I prefer the first version", "can we use the one before", "revert to v1".\n'
                                '    When this intent is detected also populate "version_number" with the\n'
                                '    version integer the user mentioned (e.g. 1 for "v1", "version 1", "the first").\n'
                                '    If no specific number is mentioned, set version_number to 1.\n'
                                '"pause_execution" — user wants to pause, stop, halt, or freeze a running execution.\n'
                                '    Examples: "pause", "stop execution", "halt it", "pause the workflow",\n'
                                '    "freeze execution", "pause it", "hold on".\n'
                                '"resume_execution" — user wants to resume, continue, or unpause a paused execution.\n'
                                '    Examples: "resume", "continue", "unpause", "keep going",\n'
                                '    "resume the workflow", "complete execution", "finish execution",\n'
                                '    "continue the execution", "let it run".\n'
                                '    NOTE: pause_execution and resume_execution take priority over approve_and_execute\n'
                                '    when the context is about controlling an already-running or paused workflow.\n'
                                '"neither" — question, greeting, or unclear intent.\n\n'
                                f"{state_hint}"
                                'JSON schema (extended):\n'
                                '{"intent": "<value>", "phases": [], "step_ids": [], "version_number": null}\n\n'
                                'Populate "phases" and "step_ids" ONLY when intent involves execution '
                                "and the user specified particular phases or steps. Otherwise leave "
                                "both as empty arrays.\n"
                                '"phases": list of phase names or numbers the user wants to run.\n'
                                '    Examples: "execute phase 1" → phases=["1"], '
                                '"run phase 2 and 3" → phases=["2","3"], '
                                '"only phase Discovery" → phases=["Discovery"].\n'
                                '"step_ids": list of step numbers (just the number) the user wants to run.\n'
                                '    Examples: "execute step 18" → step_ids=["18"], '
                                '"run steps 3 and 7" → step_ids=["3","7"], '
                                '"just step 5" → step_ids=["5"].\n'
                                "    Use plain numbers only (e.g. \"18\", not \"Step: 18\" or \"step 18\").\n"
                                'Populate "version_number" (integer) ONLY when intent is "use_version".\n\n'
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
                logger.debug(
                    "[UNIFIED_INTENT] LLM classification request sent to %s",
                    os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                )
                _resp = await _connector.chat_completion(_classifier_req)
                if _resp and _resp.choices:
                    raw = (_resp.choices[0].message.content or "").strip()
                    logger.debug(
                        "[UNIFIED_INTENT] LLM raw response (first 150 chars): %r",
                        raw[:150],
                    )
                    if raw.startswith("```"):
                        raw = re.sub(r"^```[a-z]*\n?", "", raw)
                        raw = raw.rstrip("`").strip()
                        logger.debug(
                            "[UNIFIED_INTENT] Stripped markdown fences, cleaned response: %r",
                            raw[:150],
                        )
                    parsed = json.loads(raw)
                    intent = parsed.get("intent", "neither")
                    _valid = {
                        "approve",
                        "approve_and_execute",
                        "modify",
                        "use_version",
                        "pause_execution",
                        "resume_execution",
                        "neither",
                    }
                    if intent not in _valid:
                        logger.warning(
                            "[UNIFIED_INTENT] LLM returned invalid intent %r, normalizing to 'neither'",
                            intent,
                        )
                        intent = "neither"
                    phases = [str(p) for p in (parsed.get("phases") or [])]
                    step_ids = [str(s) for s in (parsed.get("step_ids") or [])]
                    raw_ver = parsed.get("version_number")
                    version_number: int | None = None
                    if raw_ver is not None:
                        try:
                            version_number = int(raw_ver)
                        except (TypeError, ValueError):
                            version_number = None
                    logger.info(
                        "[UNIFIED_INTENT] LLM classified: intent=%s phases=%r step_ids=%r version_number=%r",
                        intent,
                        phases,
                        step_ids,
                        version_number,
                    )
                    return UnifiedIntentResult(
                        intent=intent, phases=phases, step_ids=step_ids, version_number=version_number
                    )
            except Exception as _e:
                logger.warning(
                    "[UNIFIED_INTENT] LLM classification failed: %s (%s) — falling back to safety net",
                    type(_e).__name__,
                    str(_e)[:100],
                )

        # ── Slim safety-net fallback (LLM unavailable) ──────────────────────
        # Use minimal token-based detection as fallback when LLM is unavailable.
        # LLM handles semantic understanding; safety-net handles basic keywords only.
        logger.info(
            "[UNIFIED_INTENT] Falling back to safety-net token-based detection"
        )
        _tokens = set(re.findall(r"[a-z0-9_']+", text_lower))
        logger.debug(
            "[UNIFIED_INTENT] Extracted tokens (first 20): %r",
            list(_tokens)[:20],
        )

        # Minimal keyword sets for fallback only
        _EXECUTE_TOKENS = {
            "execute", "run", "start", "launch", "proceed", "go",
            "yes", "okay", "ok", "approved", "approve",
        }
        _MODIFY_TOKENS = {"add", "remove", "change", "modify", "delete", "update"}
        _REJECT_TOKENS = {"no", "reject", "stop", "deny"}
        _PAUSE_TOKENS = {"pause", "halt", "freeze"}
        _RESUME_TOKENS = {"resume", "unpause"}

        has_execute = bool(_tokens & _EXECUTE_TOKENS)
        has_reject = bool(_tokens & _REJECT_TOKENS)
        has_modify = bool(_tokens & _MODIFY_TOKENS)
        has_pause = bool(_tokens & _PAUSE_TOKENS)
        has_resume = bool(_tokens & _RESUME_TOKENS)
        logger.debug(
            "[UNIFIED_INTENT] Safety-net token matches: execute=%s modify=%s reject=%s",
            has_execute,
            has_modify,
            has_reject,
        )

        # Decision logic: modify takes precedence if explicitly requested
        if has_pause:
            logger.info("[UNIFIED_INTENT] Safety-net fallback: pause_execution")
            return UnifiedIntentResult(intent="pause_execution")
        if has_resume:
            logger.info("[UNIFIED_INTENT] Safety-net fallback: resume_execution")
            return UnifiedIntentResult(intent="resume_execution")
        if has_modify and not has_execute:
            logger.info(
                "[UNIFIED_INTENT] Safety-net fallback: modify (modify tokens found, no execute tokens)"
            )
            return UnifiedIntentResult(intent="modify")
        if has_execute or has_reject:
            # "yes" or "no" both default to execute (approval confirmed)
            logger.info(
                "[UNIFIED_INTENT] Safety-net fallback: approve_and_execute (execute=%s, reject=%s)",
                has_execute,
                has_reject,
            )
            return UnifiedIntentResult(intent="approve_and_execute")

        logger.info(
            "[UNIFIED_INTENT] Safety-net fallback: neither (no matching tokens)"
        )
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
            request, tenant_config, workflow_state="THINKING"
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
