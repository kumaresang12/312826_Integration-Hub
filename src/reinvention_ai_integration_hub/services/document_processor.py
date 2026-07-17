"""
Document Processor
Handles document retrieval, processing, and injection into chat context.
Also handles Enterprise Memory journey context injection (from Context Builder).

Extracted from JourneyBuilderService for single responsibility.
"""

import json
import logging
import os
import re
from typing import TYPE_CHECKING, Any, Optional

from fastapi import HTTPException
from helpers.claude_skill_loader import ClaudeSkillLoader, load_journey_builder_skill
from models.chat_completion import ChatCompletionRequest, ChatMessage
from models.context_builder import ProjectContext
from services.document_retrieval_service import get_document_retrieval_service

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


_TURN_1_REMINDER = (
    "\n\n"
    "--- TURN 1 REMINDER (THIS IS THE USER'S FIRST MESSAGE) ---\n"
    "Your response MUST begin with a warm welcome message (1-2 sentences "
    "greeting the user). This applies even if you called an MCP tool -- "
    "the tool provides plan data, but you MUST still greet the user before "
    "presenting the plan. NEVER start with 'Here is your journey plan'."
)


class DocumentProcessor:
    """Handles document retrieval, formatting, and context injection."""

    def __init__(self):
        self.document_service = get_document_retrieval_service()
        self._log_caching_config()

    @staticmethod
    def _log_caching_config() -> None:
        """Log prompt caching configuration at startup."""
        enabled = os.getenv("ENABLE_PROMPT_CACHING", "true").lower() == "true"
        model = os.getenv("CHAT_MODEL", "(not set)")
        logger.info(
            "[PROMPT_CACHE] Prompt caching config: enabled=%s, default_model=%s",
            enabled,
            model,
        )

    @staticmethod
    def _supports_prompt_caching(model_name: str | None) -> bool:
        """
        Check if the model supports Anthropic-style prompt caching.

        Returns True for Anthropic/Claude models (direct API or Bedrock).
        Returns False for GPT and other non-Anthropic models.
        """
        if not model_name:
            return False

        model_lower = model_name.lower()
        anthropic_identifiers = ("claude", "sonnet", "opus", "haiku", "anthropic")
        return any(name in model_lower for name in anthropic_identifiers)

    @staticmethod
    def _is_prompt_caching_enabled() -> bool:
        """Check if prompt caching is enabled via environment variable."""
        return os.getenv("ENABLE_PROMPT_CACHING", "true").lower() == "true"

    @staticmethod
    def _content_char_length(content: str | list | None) -> int:
        """Safely compute character length of message content (string or structured blocks)."""
        if content is None:
            return 0
        if isinstance(content, str):
            return len(content)
        if isinstance(content, list):
            return sum(len(block.get("text", "")) for block in content if isinstance(block, dict))
        return 0

    def _build_system_content(
        self,
        prompt_text: str,
        turn_1_reminder: str | None,
        use_caching: bool,
    ) -> str | list[dict]:
        """
        Build system message content, using structured blocks with cache_control
        for Anthropic models or plain strings for others.

        When caching is enabled the static skill text and the dynamic Turn 1
        reminder are placed in SEPARATE content blocks so that the skill block
        gets a stable cache key across all turns (Turn 2+ simply omit the
        reminder block and still hit the cache for the skill prefix).
        """
        if not use_caching:
            if turn_1_reminder:
                return prompt_text + turn_1_reminder
            return prompt_text

        # Structured content with cache_control for Anthropic models.
        # The skill block is marked for caching; the optional Turn 1 reminder
        # is a separate uncached block so it does not invalidate the cache key.
        blocks: list[dict] = [
            {
                "type": "text",
                "text": prompt_text,
                "cache_control": {"type": "ephemeral"},
            }
        ]
        if turn_1_reminder:
            blocks.append({"type": "text", "text": turn_1_reminder})

        return blocks

    # ─── Skill Registry ────────────────────────────────────────────────────
    # Each entry defines a specialized skill that can override the default
    # journey builder. To add a new skill, just add an entry here.
    # Fields:
    #   name          — skill file name (without .md) in the skills/ directory
    #   description   — concise description for the LLM classifier
    #   pinned_agent  — agent id to pin for every step (used by WorkflowMatcher)
    _SKILL_REGISTRY: list[dict[str, str]] = [
        {
            "name": "itsm_engineering",
            "description": (
                "ITSM / Incident Management JOURNEY CREATION skill. "
                "This is a JOURNEY-ONLY skill — it builds a remediation "
                "workflow for a specific production issue. It does NOT "
                "answer questions, list data, or report on tickets. "
                "Use ONLY when the user is explicitly requesting an ACTION "
                "to be taken: FIX, RESOLVE, ADDRESS, REMEDIATE, TRIAGE, "
                "INVESTIGATE, or IMPLEMENT a hotfix/change for a specific "
                "ServiceNow incident, ITSM ticket, production bug, outage, "
                "or Jira issue. "
                "Required signals: an action verb (fix / resolve / address / "
                "remediate / triage / investigate / implement hotfix) combined "
                "with a concrete incident or ticket reference. "
                "Examples that DO match: 'fix the SEV-1 incident', "
                "'resolve ticket INC123', 'implement a hotfix for the outage', "
                "'address the production bug', 'remediate the ServiceNow "
                "incident'."
            ),
            "pinned_agent": "itsm-orchestrator-001",
            "pinned_agent_overrides": {
                "Root Cause Analysis": "rca-cross-signal-001",
            },
        },
        {
            "name": "ump_journey_builder",
            "description": (
                "UMP product launch and market research skill. Use for product strategy, "
                "market sizing, competitor benchmarking, consumer insights, and go-to-market "
                "planning requests such as Swiggy-like product launches and insight generation."
            ),
            "pinned_agent": "",
        },
        {
            "name": "nond_journey_builder",
            "description": (
                "Forward engineering and delivery skill. Use when user provides BRD/business "
                "requirements and asks to design, build, deploy, migrate, operate, or modernize "
                "applications and cloud/data platforms end-to-end."
            ),
            "pinned_agent": "",
        },
        {
            "name": "ask_mode",
            "description": (
                "Enterprise Knowledge Q&A skill. Use when the user is asking a question, "
                "seeking information, requesting explanations, or looking for answers from "
                "enterprise knowledge — NOT requesting a journey plan, execution, or workflow. "
                "Examples: 'what is...', 'explain...', 'how does X work', 'tell me about...', "
                "'summarize the document', 'what are the best practices for...'"
            ),
            "pinned_agent": "",
        },
    ]

    @classmethod
    def get_skill_registry(cls) -> list[dict[str, str]]:
        """Return the skill registry for use by other services."""
        return cls._SKILL_REGISTRY

    @classmethod
    def get_pinned_agent_map(cls) -> dict[str, str]:
        """Build skill→pinned_agent map from the registry."""
        return {
            s["name"]: s["pinned_agent"]
            for s in cls._SKILL_REGISTRY
            if s.get("pinned_agent")
        }

    @classmethod
    def get_pinned_agent_overrides_map(cls) -> dict[str, dict[str, str]]:
        """Build skill→{sub_phase→agent_id} overrides map from the registry.

        When a skill has ``pinned_agent_overrides``, specific SubPhases are
        routed to a different agent instead of the blanket ``pinned_agent``.
        """
        return {
            s["name"]: s["pinned_agent_overrides"]
            for s in cls._SKILL_REGISTRY
            if s.get("pinned_agent_overrides")
        }

    def _keyword_skill_match(self, text: str) -> str | None:
        """Return a deterministic skill match only for ITSM (high-signal).

        ITSM is a journey-creation flow only. Match exclusively on action
        phrases that combine a remediation verb (fix/resolve/address/
        remediate/triage/investigate/implement-hotfix) with a ticket or
        incident target. Bare nouns ("ticket", "incident", "servicenow",
        "jira", "outage") are intentionally NOT matched here because they
        also appear in ask-mode questions like "provide details of the
        tickets..." or "how many incidents...".

        Journey building skills (ump/nond) are routed non-deterministically
        via the LLM classifier to allow flexible intent interpretation.
        """
        _t = (text or "").lower()
        if not _t:
            return None

        itsm_action_phrases = (
            "fix incident", "fix the incident",
            "fix ticket", "fix the ticket",
            "fix servicenow", "fix the servicenow",
            "fix jira", "fix the jira",
            "fix outage", "fix the outage",
            "fix production bug", "fix the production bug",
            "resolve incident", "resolve the incident",
            "resolve ticket", "resolve the ticket",
            "resolve servicenow", "resolve the servicenow",
            "resolve jira", "resolve the jira",
            "resolve outage", "resolve the outage",
            "address incident", "address the incident",
            "address ticket", "address the ticket",
            "address outage", "address the outage",
            "remediate incident", "remediate the incident",
            "remediate ticket", "remediate the ticket",
            "remediate outage", "remediate the outage",
            "triage incident", "triage the incident",
            "triage ticket", "triage the ticket",
            "investigate incident", "investigate the incident",
            "investigate ticket", "investigate the ticket",
            "investigate outage", "investigate the outage",
            "implement hotfix", "deploy hotfix", "apply hotfix",
            "implement a hotfix", "deploy a hotfix", "apply a hotfix",
            "sev-1", "sev-2", "sev-3",
            "sev1 incident", "sev2 incident", "sev3 incident",
            "p1 incident", "p2 incident", "p3 incident",
        )

        if any(p in _t for p in itsm_action_phrases):
            return "itsm_engineering"
        return None

    @staticmethod
    def _is_prompt_routing_enabled() -> bool:
        """Whether prompt-based skill auto-classification is allowed.

        Controlled by ``ENABLE_PROMPT_BASED_ROUTING`` env var (default
        ``true`` to preserve legacy behavior). When ``false``, the
        backend never runs the keyword or LLM classifier — it only
        respects the explicit client-supplied flags ``ask_mode`` /
        ``itsm_mode`` / pre-set ``active_skill``, and falls back to the
        ``SKILL_SET`` env var for everything else.
        """
        return os.getenv(
            "ENABLE_PROMPT_BASED_ROUTING", "true"
        ).strip().lower() in ("true", "1", "yes", "on")

    async def detect_skill_for_request(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
    ) -> str | None:
        """Determine which specialized skill should handle this request.

        Resolution order (single source of truth for skill routing):

        1. ``request.active_skill`` (pre-set by an upstream caller — e.g.
           the journey builder pinned ``itsm_engineering`` when
           ``itsm_mode=True``) — honored unconditionally.
        2. ``request.ask_mode`` — returns ``"ask_mode"`` so the
           ``ask_mode.md`` system prompt is loaded.
        3. ``request.itsm_mode`` — returns ``"itsm_engineering"``.
        4. If ``ENABLE_PROMPT_BASED_ROUTING=false``, return ``None`` so
           ``inject_passthrough_prompt`` falls back to the ``SKILL_SET``
           env-configured journey builder skill.
        5. Otherwise, run the keyword fast-path + LLM classifier.

        Returns:
            Skill name (e.g. ``"itsm_engineering"`` or ``"ask_mode"``) or
            ``None`` for the default journey builder fallback.
        """
        # 1. Pre-set active_skill wins.
        pre_set = getattr(request, "active_skill", None)
        if pre_set:
            logger.info(
                "[SKILL_ROUTING] Skill already set: %s — skipping detection",
                pre_set,
            )
            return pre_set

        # 2. Explicit ask_mode flag — load ask_mode.md regardless of toggle.
        if getattr(request, "ask_mode", False):
            logger.info(
                "[SKILL_ROUTING] Client supplied ask_mode=True — pinning skill='ask_mode'"
            )
            return "ask_mode"

        # 3. Explicit itsm_mode flag — load itsm_engineering.md.
        if getattr(request, "itsm_mode", False):
            logger.info(
                "[SKILL_ROUTING] Client supplied itsm_mode=True — pinning skill='itsm_engineering'"
            )
            return "itsm_engineering"

        # 4. Prompt-based routing toggle — production-stable mode skips
        #    the keyword + LLM classifier entirely so an "ask"-style query
        #    can never be auto-promoted to a journey skill (and vice versa).
        if not self._is_prompt_routing_enabled():
            logger.info(
                "[SKILL_ROUTING] ENABLE_PROMPT_BASED_ROUTING=false — "
                "no explicit mode flag set; falling back to SKILL_SET=%s",
                os.getenv("SKILL_SET", "nond_journey_builder"),
            )
            return None

        if not self._SKILL_REGISTRY:
            return None

        # Extract last user message text
        user_messages = [m for m in request.messages if m.role == "user"]
        if not user_messages:
            return None

        last_msg = user_messages[-1]
        if isinstance(last_msg.content, str):
            text = last_msg.content
        elif isinstance(last_msg.content, list):
            text = " ".join(
                block.get("text", "") for block in last_msg.content
                if isinstance(block, dict) and block.get("type") == "text"
            )
        else:
            return None

        if not text.strip():
            return None

        keyword_skill = self._keyword_skill_match(text)
        if keyword_skill:
            logger.info(
                "[SKILL_ROUTING] Keyword matched specialized skill: %s",
                keyword_skill,
            )
            return keyword_skill

        # Build skills list for classifier prompt
        skills_list = "\n".join(
            f'- "{s["name"]}": {s["description"]}'
            for s in self._SKILL_REGISTRY
        )

        system_prompt = (
            "You are a skill classifier. Given a user message, determine which "
            "specialized skill should handle it.\n\n"
            f"AVAILABLE SKILLS:\n{skills_list}\n\n"
            "DEFAULT: If the message does not clearly match any specialized skill, "
            'return "default". Be conservative — only route to a specialized skill '
            "when clearly relevant.\n\n"
            "RULES:\n"
            "- Return ONLY valid JSON, no markdown fences, no extra text.\n"
            "- If uncertain, return default.\n\n"
            "OUTPUT FORMAT:\n"
            '{"skill": "itsm_engineering", "confidence": 0.95}\n'
            '{"skill": "default", "confidence": 0.9}\n'
        )

        from core.mcp_connector import MCPConnector

        classifier_model = os.getenv("CLASSIFIER_MODEL") or os.getenv("CHAT_MODEL", "auto")

        classifier_req = ChatCompletionRequest(
            messages=[
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=text[:500]),
            ],
            model=classifier_model,
            temperature=0.0,
            max_tokens=100,
            stream=False,
        )

        connector = MCPConnector(
            tenant_config=tenant_config,
            include_mcp_tools=False,
        )

        try:
            resp = await connector.chat_completion(classifier_req)
            if not (resp and resp.choices):
                logger.warning("[SKILL_ROUTING] Skill classification returned empty response")
                return None

            raw = (resp.choices[0].message.content or "").strip()
            # Strip markdown fences
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                fence_pos = raw.find("```")
                if fence_pos != -1:
                    raw = raw[:fence_pos].strip()
                else:
                    raw = raw.rstrip("`").strip()

            # Extract first JSON object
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
            skill = parsed.get("skill", "default")

            # Validate against registry
            valid_skills = {s["name"] for s in self._SKILL_REGISTRY}
            if skill != "default" and skill not in valid_skills:
                logger.warning("[SKILL_ROUTING] LLM returned unknown skill: %s", skill)
                return None

            if skill == "default":
                logger.info("[SKILL_ROUTING] LLM classified as default (no specialized skill)")
                return None

            logger.info(
                "[SKILL_ROUTING] LLM classified skill: %s (confidence=%.2f)",
                skill, parsed.get("confidence", 0.0),
            )
            return skill

        except Exception as e:
            logger.warning("[SKILL_ROUTING] Skill classification failed: %s", e)
            return None

    def inject_passthrough_prompt(self, request: ChatCompletionRequest) -> None:
        """
        Inject Journey Builder system prompt into the request messages.

        For Anthropic/Bedrock Claude models, uses structured content with
        cache_control to enable prompt caching (up to 90% cost reduction and
        85% latency reduction on cached hits).

        For GPT and other models, uses plain string content.

        Loads the specialized skill from ``request.active_skill`` if set
        (pre-detected via LLM by ``detect_skill_for_request``), otherwise
        falls back to the default journey builder skill.
        """
        if not request.messages:
            return

        journey_mode = getattr(request, "journey_builder_mode", "conversational")
        if journey_mode not in ["conversational", "form"]:
            logger.warning(
                "Invalid journey_builder_mode '%s', defaulting to 'conversational'",
                journey_mode,
            )
            journey_mode = "conversational"

        # ─── Skill routing (LLM-driven) ──────────────────────────────────
        active_skill = getattr(request, "active_skill", None)
        if active_skill:
            prompt_content = ClaudeSkillLoader.load_skill(active_skill)
            # Generated by GitHub Copilot
            logger.info(
                "🧩 [SKILL_ROUTING] Loaded specialized skill '%s' - %d characters",
                active_skill,
                len(prompt_content),
            )
        else:
            prompt_content = load_journey_builder_skill(mode=journey_mode)
            # Generated by GitHub Copilot
            logger.info(
                "🧩 Loaded Journey Builder skill in '%s' mode - %d characters",
                journey_mode,
                len(prompt_content),
            )

        # Detect Turn 1 (first user message) to append a focused reminder.
        # The reminder is kept separate from the skill text so the skill's
        # cache key is identical on every turn.
        user_msg_count = sum(1 for msg in request.messages if msg.role == "user")
        turn_1_reminder: str | None = None
        if user_msg_count <= 1:
            turn_1_reminder = _TURN_1_REMINDER
            logger.info("Turn 1 detected - will include welcome-message reminder")

        # Determine if we should use prompt caching
        model_name = request.model or os.getenv("CHAT_MODEL", "")
        use_caching = (
            self._is_prompt_caching_enabled()
            and self._supports_prompt_caching(model_name)
        )

        if use_caching:
            logger.info(
                "[PROMPT_CACHE] Prompt caching ACTIVE for this request "
                "(model=%s, prompt_chars=%d)",
                model_name,
                len(prompt_content),
            )
        else:
            reason = (
                "model not supported"
                if self._is_prompt_caching_enabled()
                else "disabled by ENABLE_PROMPT_CACHING env var"
            )
            logger.info(
                "[PROMPT_CACHE] Prompt caching INACTIVE for this request "
                "(model=%s, reason=%s)",
                model_name,
                reason,
            )

        system_content = self._build_system_content(
            prompt_content, turn_1_reminder, use_caching
        )

        # Inject into existing system message or create a new one
        has_system_msg = any(msg.role == "system" for msg in request.messages)

        if has_system_msg:
            for msg in request.messages:
                if msg.role == "system":
                    existing = msg.content or ""
                    if use_caching:
                        # Merge: existing content becomes the first block,
                        # skill + optional reminder follow as structured blocks.
                        existing_blocks: list[dict] = []
                        if isinstance(existing, list):
                            existing_blocks = existing
                        elif existing:
                            existing_blocks = [{"type": "text", "text": existing}]

                        if isinstance(system_content, list):
                            existing_blocks.extend(system_content)
                        else:
                            existing_blocks.append({"type": "text", "text": system_content})

                        msg.content = existing_blocks
                    else:
                        existing_str = (
                            existing
                            if isinstance(existing, str)
                            else " ".join(
                                b.get("text", "") for b in existing if isinstance(b, dict)
                            )
                        )
                        msg.content = (
                            f"{existing_str}\n\n{system_content}"
                            if isinstance(system_content, str)
                            else system_content
                        )
                    break
        else:
            system_msg = ChatMessage(role="system", content=system_content)
            request.messages.insert(0, system_msg)

        logger.info(
            "Injected Journey Builder prompt (mode=%s, caching=%s, model=%s)",
            journey_mode,
            use_caching,
            model_name,
        )

    async def process_documents(
        self,
        request: ChatCompletionRequest,
        tenant_config: Optional["TenantConfig"] = None,
        subject_token: str | None = None,
    ) -> bool:
        """
        Process document references in the request - retrieve content and inject into context.

        Uses conversation summarization (via tenant's LiteLLM) to create intelligent search
        queries for RAG retrieval.

        Returns:
            True if documents were processed, False otherwise
        """
        if not request.documents:
            return False

        logger.info(
            f"Processing {len(request.documents)} document(s) for context injection"
        )

        try:
            document_contents = await self.document_service.retrieve_documents(
                document_refs=request.documents,
                messages=request.messages,
                similarity_percentage=15,
                tenant_config=tenant_config,
                subject_token=subject_token,
                locale=getattr(request, "locale", None),
            )

            if not document_contents:
                logger.warning(
                    "No document contents retrieved - continuing without document context"
                )
                return False

            document_context = self.document_service.format_documents_for_context(
                document_contents, max_chars_per_doc=15000
            )

            logger.info(f"Document context formatted: {len(document_context)} chars")

            self._inject_document_context(request, document_context)

            total_content_size = sum(
                self._content_char_length(msg.content) for msg in request.messages
            )
            logger.info(
                f"Successfully injected {len(document_contents)} document(s) into context. "
                f"Messages: {len(request.messages)}, Total content size: {total_content_size} chars"
            )
            return True

        except HTTPException as e:
            logger.error(
                f"Document retrieval HTTP error (status {e.status_code}): {e.detail}. "
                f"Continuing without document context."
            )
            logger.warning(
                "Continuing request without document context due to HTTP error"
            )
            return False
        except Exception as e:
            logger.error(f"Error processing documents: {e!s}", exc_info=True)
            logger.warning("Continuing request without document context due to error")
            return False

    def _inject_document_context(
        self, request: ChatCompletionRequest, document_context: str
    ) -> None:
        """
        Inject document content into the conversation context.

        Strategy: Append document content to the LAST user message
        This avoids consecutive user messages which some LLMs reject.
        """
        if not document_context:
            return

        last_user_idx = -1
        for i, msg in enumerate(request.messages):
            if msg.role == "user":
                last_user_idx = i

        if last_user_idx >= 0:
            original_content = request.messages[last_user_idx].content or ""
            request.messages[last_user_idx].content = (
                f"{original_content}\n\n[UPLOADED DOCUMENTS]\n{document_context}"
            )
            logger.info(
                f"Appended document context to user message at index {last_user_idx}"
            )
        else:
            document_message = ChatMessage(
                role="user",
                content=f"Please analyze the following documents:\n\n{document_context}",
            )
            request.messages.append(document_message)
            logger.info("Created new user message with document context")

    @staticmethod
    def inject_journey_context(
        request: ChatCompletionRequest,
        journey_context: str,
    ) -> None:
        """Inject Enterprise Memory journey context into the system prompt.

        Unlike user-uploaded document context (appended to the last user message),
        journey context from Enterprise Memory is injected into the system message
        so the LLM treats it as authoritative reference material alongside the
        ``journey_builder.md`` skill prompt.

        This method should be called BEFORE ``inject_passthrough_prompt`` so the
        journey context appears before the skill instructions in the system message.
        """
        if not journey_context:
            return

        if not request.messages:
            return

        has_system = any(msg.role == "system" for msg in request.messages)
        if has_system:
            for msg in request.messages:
                if msg.role == "system":
                    existing = msg.content or ""
                    if isinstance(existing, str):
                        msg.content = f"{existing}\n\n{journey_context}"
                    elif isinstance(existing, list):
                        existing.append({"type": "text", "text": journey_context})
                        msg.content = existing
                    else:
                        msg.content = journey_context
                    break
        else:
            request.messages.insert(
                0, ChatMessage(role="system", content=journey_context)
            )

        has_synthesis = "SYNTHESIS INSTRUCTIONS" in journey_context
        has_em_context = "[ENTERPRISE MEMORY CONTEXT" in journey_context
        logger.info(
            "[CONTEXT_BUILDER] Injected %d chars of journey context into system prompt "
            "(has_em_data=%s, has_synthesis_instructions=%s)",
            len(journey_context),
            has_em_context,
            has_synthesis,
        )
        logger.info(
            "[CONTEXT_BUILDER] Journey context preview (first 500 chars):\n%s",
            journey_context[:500],
        )

    @staticmethod
    def inject_project_context(
        request: ChatCompletionRequest,
        project_context: ProjectContext,
    ) -> None:
        """Inject project context metadata into the system prompt.

        The project context block is prepended to (or inserted as) the system
        message so the LLM is aware of project-level information on every turn.
        When a client name is present the block instructs the LLM to skip
        asking for it during context gathering.

        For ITSM projects (``project_context.type == 'itsm'``) the GitHub
        repository URL and branch are surfaced so the ITSM skill can embed
        them directly in step descriptions
        (``Repository: <url> | Branch: <name>``) and skip the in-step
        Collect GitHub Repository HITL pause. The GitHub token is
        intentionally NOT placed into the LLM-visible system prompt
        (treated as a secret) — it flows separately via execution metadata.
        """
        parts: list[str] = [
            "[PROJECT CONTEXT START]",
            f"Project Name: {project_context.project_name}",
        ]
        if project_context.project_id:
            parts.append(f"Project ID: {project_context.project_id}")
        parts.append(f"Description: {project_context.project_description}")
        if project_context.client:
            parts.append(f"Client: {project_context.client}")
        if project_context.industry:
            parts.append(f"Industry: {', '.join(project_context.industry)}")

        # ── ITSM-specific repository fields ───────────────────────────────
        # When the canvas tags the project as ITSM and pre-supplies the
        # repository coordinates, surface them here so the ITSM skill can
        # inject them into step descriptions and skip the Step 4 HITL.
        if project_context.has_itsm_repo():
            parts.append("Project Type: itsm")
            parts.append(f"GitHub Repository: {project_context.github_url}")
            branch = project_context.github_branch
            parts.append(f"GitHub Branch: {branch}")
            parts.append(
                "NOTE: This is an ITSM engineering project and the GitHub "
                "repository URL and branch are pre-supplied above. Do NOT "
                "ask the user for the repository URL, branch, or access "
                "token at any point. Use the values above directly when "
                "composing step descriptions: append "
                f"`Repository: {project_context.github_url} | Branch: {branch}.` "
                "as a second sentence after the existing "
                "`Context: incident=<INC...>.` sentence in every step "
                "description. The incident ID MUST be terminated by a "
                "period (NEVER a semicolon — the orchestrator's parser "
                "would capture the punctuation as part of the ticket ID). "
                "The access token is held securely server-side and "
                "forwarded to the orchestrator at execution time."
            )
        # ── Generic / reverse_eng repository fields ───────────────────────
        # When the project context carries a repo URL (type is empty or
        # 'reverse_eng'), surface whatever is already known and instruct
        # the LLM to ask the user for any of the three values that are
        # still missing before proceeding.  All three fields share the
        # same ask-if-missing behaviour for the reverse_eng flow.
        elif project_context.github_url or (
            (project_context.type or "").strip().lower() == "reverse_eng"
        ):
            branch = project_context.github_branch or ""
            has_url = bool(project_context.github_url)
            has_branch = bool(branch)
            has_token = bool(project_context.github_token)
            has_output_doc_branch = bool(project_context.output_doc_branch)

            if has_url:
                parts.append(f"GitHub Repository: {project_context.github_url}")
            if has_branch:
                parts.append(f"GitHub Branch: {branch}")
            if has_output_doc_branch:
                parts.append(f"Output Doc Branch: {project_context.output_doc_branch}")

            missing: list[str] = []
            if not has_url:
                missing.append("the GitHub repository URL")
            if not has_branch:
                missing.append("the branch name (default: main)")
            if not has_token:
                missing.append("a Personal Access Token (PAT) for the repository")
            if not has_output_doc_branch:
                missing.append("the output documentation branch (outputDocBranch)")

            if missing:
                missing_str = ", ".join(missing)
                parts.append(
                    f"NOTE: Before building the journey plan, ask the user "
                    f"for the following missing information: {missing_str}. "
                    "Collect ALL missing values in a single message before "
                    "proceeding. Once all four values (repository URL, "
                    "branch, PAT token, and output documentation branch) "
                    "are available — whether from the project context above "
                    "or from the user's reply — use them directly and do "
                    "not ask again."
                )
            else:
                parts.append(
                    "NOTE: The GitHub repository URL, branch, PAT token, and "
                    "output documentation branch are all pre-supplied above. "
                    "Use them directly and do not ask the user for any "
                    "repository credentials."
                )

        # When client AND industry are already known, instruct the LLM to skip
        # context-gathering questions that duplicate this information.
        known_fields: list[str] = []
        if project_context.client:
            known_fields.append("client/account name")
        if project_context.industry:
            known_fields.append("industry")
        if known_fields:
            fields_str = " and ".join(known_fields)
            parts.append(
                f"NOTE: The {fields_str} is already known from the project context. "
                f"Do NOT ask the user for {fields_str} during context gathering. "
                "Skip any context-gathering questions whose answers are already "
                "provided above and proceed to the next unanswered question."
            )
        parts.append("[PROJECT CONTEXT END]")

        project_block = "\n".join(parts)

        if not request.messages:
            request.messages.insert(
                0, ChatMessage(role="system", content=project_block)
            )
            return

        has_system = any(msg.role == "system" for msg in request.messages)
        if has_system:
            for msg in request.messages:
                if msg.role == "system":
                    existing = msg.content or ""
                    if isinstance(existing, str):
                        msg.content = f"{project_block}\n\n{existing}"
                    elif isinstance(existing, list):
                        existing.insert(
                            0, {"type": "text", "text": project_block}
                        )
                        msg.content = existing
                    else:
                        msg.content = project_block
                    break
        else:
            request.messages.insert(
                0, ChatMessage(role="system", content=project_block)
            )

        logger.info(
            "[PROJECT_CONTEXT] Injected %d chars of project context into system prompt",
            len(project_block),
        )
