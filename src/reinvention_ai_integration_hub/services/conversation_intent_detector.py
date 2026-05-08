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

    intent: str  # "approve_and_execute", "approve", "modify", "use_version", "neither"
    phases: list[str] = field(default_factory=list)
    step_ids: list[str] = field(default_factory=list)
    version_number: int | None = None  # populated when intent == "use_version"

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

    def to_execution_result(self) -> "ExecutionIntentResult":
        return ExecutionIntentResult(
            should_execute=self.is_approve,
            phases=self.phases,
            step_ids=self.step_ids,
        )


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
                                '    "resume", "resume execution", "restart", "restart execution",\n'
                                '    "can u restart", "can you restart", "re-run", "rerun", "run again".\n'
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

        has_execute = bool(_tokens & _EXECUTE_TOKENS)
        has_reject = bool(_tokens & _REJECT_TOKENS)
        has_modify = bool(_tokens & _MODIFY_TOKENS)
        logger.debug(
            "[UNIFIED_INTENT] Safety-net token matches: execute=%s modify=%s reject=%s",
            has_execute,
            has_modify,
            has_reject,
        )

        # Decision logic: modify takes precedence if explicitly requested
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

    async def is_genwizard_proxy_query(
        self, user_message: str, tenant_config=None
    ) -> bool:
        """Detect whether the user message is a GenWizardProxy task.

        Covers: code migration, greenfield development, enhancements/feature
        additions, refactoring, containerisation, and CI/CD setup — i.e. any
        task that should be handled by the GenWizardProxy pipeline.

        Makes a single cheap LLM call (max 5 tokens) that returns 'yes' or 'no'.
        Falls back to a minimal token-based heuristic if the LLM is unavailable.

        Args:
            user_message: The raw user message text to classify.
            tenant_config: Tenant configuration for LLM access.

        Returns:
            True  — message is a concrete software build/migrate/enhance request.
            False — anything else (general chat, mixed M1 query, etc.).
        """
        if not user_message or not user_message.strip():
            return False

        # Replace any URLs with a neutral placeholder before classification so
        # the LLM judges intent from what the user is *asking to do*, not from
        # words embedded in a URL (e.g. "modernize-legacy-cobol-app").
        _msg_for_classifier = re.sub(r"https?://\S+", "<url>", user_message)

        if tenant_config:
            try:
                _classifier_req = ChatCompletionRequest(
                    model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                    messages=[
                        ChatMessage(
                            role="system",
                            content=(
                                "You classify user messages for a software engineering assistant.\n\n"
                                "Answer YES when the user is making a concrete software engineering request in any of these categories:\n"
                                "- CODE MIGRATION: moving a codebase from one programming language or software framework to another\n"
                                "  e.g. Java → Python, Angular → React, Node.js → Go, Spring Boot → FastAPI\n"
                                "- GREENFIELD: building a new software application, service, or API from scratch\n"
                                "- ENHANCEMENT: adding a feature, capability, or module to an existing software codebase\n"
                                "- REFACTORING: restructuring or modernising existing source code\n"
                                "- CONTAINERISATION / DEPLOYMENT: packaging or deploying a software application with Docker/K8s\n"
                                "- CI/CD / API / DATABASE SCHEMA: setting up pipelines, REST/GraphQL APIs, or DB schemas in code\n\n"
                                "Answer NO for everything else, including:\n"
                                "- Capability questions: 'Can you help me with migration?', 'What can you build?'\n"
                                "- Vague interest: 'I need help with some code', 'I want to migrate something'\n"
                                "- Greetings or small talk\n"
                                "- Repo actions without a build task: cloning, sharing, or pointing to a repository URL WITHOUT stating a migration/build target\n"
                                "  IMPORTANT: If the message states a target language or framework ('to Swift', 'to Python', 'to React') it is YES regardless of whether a URL is also present.\n"
                                "  IMPORTANT: A URL replacing rule — a URL may appear as <url> after masking. Judge ONLY the verb and target: 'migrate ... to [lang]' = YES, 'clone/share/view <url>' = NO.\n"
                                "- Cloud infrastructure migration: moving servers, VMs, workloads, or infrastructure to the cloud\n"
                                "- Data platform migration: migrating data warehouses, databases, or analytics platforms to the cloud\n"
                                "- ERP / CRM / SaaS implementations: SAP, Salesforce, Oracle, Dynamics\n"
                                "- IT operations, managed services, or managed infrastructure\n"
                                "- Business transformation, digital strategy, or operating model changes\n\n"
                                "Examples:\n"
                                "  'Migrate this Java Spring Boot app to Python FastAPI' → YES\n"
                                "  'Convert our Angular codebase to React' → YES\n"
                                "  'Add surround view monitoring to our existing driver monitoring system' → YES\n"
                                "  'Build a new FastAPI microservice for authentication' → YES\n"
                                "  'Containerise this Node.js app with Docker and deploy it' → YES\n"
                                "  'Add OAuth2 support to our existing Python service' → YES\n"
                                "  'I want to migrate my React workspace to Python' → YES\n"
                                "  'Please migrate this to Swift based application: <url>' → YES\n"
                                "  'Migrate this to a Python microservice: <url>' → YES\n"
                                "  'Convert this codebase to Go: <url>' → YES\n"
                                "  'Hi can you clone this repo? https://github.com/org/modernize-legacy-typescript-app' → NO\n"
                                "  'Can you clone this repo for me?' → NO\n"
                                "  'Clone https://github.com/org/some-app' → NO\n"
                                "  'Can you help me with code migration?' → NO\n"
                                "  'I want to migrate something' → NO\n"
                                "  'I need to do some code work' → NO\n"
                                "  'Help me manage my cloud infrastructure' → NO\n"
                                "  'We want to migrate our data platform to the cloud and use managed databases' → NO\n"
                                "  'Move our on-premises servers to AWS' → NO\n"
                                "  'Implement SAP S/4HANA for our finance division' → NO\n"
                                "  'We need a cloud-native data lake with real-time analytics' → NO\n\n"
                                "Reply with one word: yes or no."
                            ),
                        ),
                        ChatMessage(role="user", content=_msg_for_classifier),
                    ],
                    temperature=0.0,
                    max_tokens=5,
                    stream=False,
                )
                _connector = MCPConnector(
                    tenant_config=tenant_config,
                    include_mcp_tools=False,
                )
                _resp = await _connector.chat_completion(_classifier_req)
                if _resp and _resp.choices:
                    word = (_resp.choices[0].message.content or "").strip().lower()
                    result = word.startswith("yes")
                    logger.info(
                        "[GENWIZARD_PROXY_INTENT] LLM classified: %s (raw=%r)",
                        "yes" if result else "no",
                        word,
                    )
                    return result
            except Exception as _e:
                logger.warning(
                    "[GENWIZARD_PROXY_INTENT] LLM classification failed — falling back to safety net: %s",
                    _e,
                )

        # ── Slim safety-net fallback (LLM unavailable) ──────────────────────
        _tokens = set(re.findall(r"[a-z0-9_']+", _msg_for_classifier.lower()))
        _MIGRATE_TOKENS = {
            "migrate", "migration", "migrating", "port", "porting",
            "convert", "converting", "conversion", "refactor", "rewrite",
            "transpile", "translate",
            # enhancements / greenfield
            "implement", "add", "build", "create", "develop", "generate",
            "scaffold", "containerise", "containerize", "deploy", "dockerise",
            "dockerize", "enhancement", "feature", "greenfield",
        }
        result = bool(_tokens & _MIGRATE_TOKENS)
        logger.info(
            "[GENWIZARD_PROXY_INTENT] Safety-net fallback: %s (tokens matched: %r)",
            "yes" if result else "no",
            _tokens & _MIGRATE_TOKENS,
        )
        return result

    async def detect_gwp_task_type(
        self, user_message: str, tenant_config=None
    ) -> str:
        """Classify a confirmed GWP query into migration | greenfield | enhancement.

        Returns one of: "migration", "greenfield", "enhancement".
        Falls back to "migration" on any error so Gate 3 workspace resolution
        still fires as a safe default.
        """
        if not user_message or not user_message.strip():
            return "migration"

        _msg = re.sub(r"https?://\S+", "<url>", user_message)

        if tenant_config:
            try:
                _req = ChatCompletionRequest(
                    model=os.getenv("CHAT_MODEL", "bedrock-claude-3-5-sonnet"),
                    messages=[
                        ChatMessage(
                            role="system",
                            content=(
                                "Classify the user's software engineering request into exactly one category.\n\n"
                                "MIGRATION — porting or rewriting an existing codebase to a new language or framework.\n"
                                "  Examples: 'Migrate this Java app to Python', 'Convert our COBOL to Go', 'Rewrite in Rust'.\n"
                                "  Also use MIGRATION when a GitHub URL (<url>) is provided alongside a migration intent.\n\n"
                                "GREENFIELD — building a new application, service, API, or website from scratch with no existing codebase.\n"
                                "  Examples: 'Build a task manager web app', 'Create a new FastAPI service', 'Generate a React dashboard'.\n\n"
                                "ENHANCEMENT — adding features, fixing bugs, refactoring, or improving an existing codebase in-place.\n"
                                "  Examples: 'Add OAuth2 to our existing service', 'Refactor this module for performance'.\n\n"
                                "Reply with ONE word only: MIGRATION, GREENFIELD, or ENHANCEMENT."
                            ),
                        ),
                        ChatMessage(role="user", content=_msg),
                    ],
                    temperature=0.0,
                    max_tokens=5,
                    stream=False,
                )
                _connector = MCPConnector(
                    tenant_config=tenant_config,
                    include_mcp_tools=False,
                )
                _resp = await _connector.chat_completion(_req)
                if _resp and _resp.choices:
                    word = (_resp.choices[0].message.content or "").strip().upper()
                    if "GREENFIELD" in word:
                        task_type = "greenfield"
                    elif "ENHANCEMENT" in word:
                        task_type = "enhancement"
                    else:
                        task_type = "migration"
                    logger.info(
                        "[GWP_TASK_TYPE] Classified as %s (raw=%r)",
                        task_type,
                        word,
                    )
                    return task_type
            except Exception as _e:
                logger.warning(
                    "[GWP_TASK_TYPE] LLM classification failed — defaulting to migration: %s", _e
                )

        # Safety-net: keyword heuristic
        _tokens = set(re.findall(r"[a-z0-9]+", _msg.lower()))
        if _tokens & {"build", "create", "generate", "scaffold", "new", "greenfield", "from", "scratch"}:
            if not (_tokens & {"migrate", "migration", "port", "convert", "rewrite", "existing"}):
                return "greenfield"
        if _tokens & {"add", "enhance", "refactor", "improve", "fix", "extend", "update", "feature"}:
            return "enhancement"
        return "migration"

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
