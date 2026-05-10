"""
Document Processor
Handles document retrieval, processing, and injection into chat context.
Also handles Enterprise Memory journey context injection (from Context Builder).

Extracted from JourneyBuilderService for single responsibility.
"""

import logging
import os
from typing import TYPE_CHECKING, Optional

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

    # ─── ITSM Skill Trigger Keywords ─────────────────────────────────────────
    # When the user's first message contains any of these keywords, the system
    # dynamically loads the ITSM Engineering skill instead of the default
    # journey builder skill.
    _ITSM_TRIGGER_KEYWORDS = [
        # ITSM / ServiceNow specific
        "itsm",
        "servicenow",
        "service-now",
        "snow ticket",
        "incident",
        "inc0",
        "inc00",
        # Ticket / issue tracking generic
        "fix ticket",
        "fix issue",
        "fix bug",
        "fix the ticket",
        "fix the incident",
        "fix the issue",
        "resolve ticket",
        "ticket resolution",
        "ticket fix",
        "production issue",
        "production bug",
        "prod issue",
        "hotfix",
        "hot fix",
        # Jira / ADO / other trackers
        "jira ticket",
        "jira issue",
        "jira bug",
        "ado ticket",
        "azure devops ticket",
        "bug fix",
        "bugfix",
        "defect fix",
        "defect resolution",
        # Incident management
        "incident resolution",
        "incident remediation",
        "incident fix",
        "resolve incident",
        "fix incident",
        "p1 issue",
        "p2 issue",
        "sev1",
        "sev2",
        "severity 1",
        "severity 2",
        "critical issue",
        "outage fix",
        # Change management
        "change request",
        "cr fix",
        "code fix for ticket",
    ]

    def _detect_itsm_skill_override(self, request: ChatCompletionRequest) -> str | None:
        """Check if the user's message triggers the ITSM Engineering skill.

        Inspects the last user message for ITSM-related keywords. If a match
        is found, returns the ITSM skill file name to load instead of the
        default journey builder skill.

        Returns:
            Skill file name (without .md) if ITSM detected, else None.
        """
        user_messages = [m for m in request.messages if m.role == "user"]
        if not user_messages:
            return None

        # Check the last user message (handles both str and list content)
        last_msg = user_messages[-1]
        if isinstance(last_msg.content, str):
            text = last_msg.content.lower()
        elif isinstance(last_msg.content, list):
            # Structured content blocks — extract text parts
            text = " ".join(
                block.get("text", "") for block in last_msg.content
                if isinstance(block, dict) and block.get("type") == "text"
            ).lower()
        else:
            return None

        for keyword in self._ITSM_TRIGGER_KEYWORDS:
            if keyword in text:
                logger.info(
                    "[ITSM_ROUTING] Detected ITSM keyword '%s' — loading itsm_engineering skill",
                    keyword,
                )
                return "itsm_engineering"

        return None

    def inject_passthrough_prompt(self, request: ChatCompletionRequest) -> None:
        """
        Inject Journey Builder system prompt into the request messages.

        For Anthropic/Bedrock Claude models, uses structured content with
        cache_control to enable prompt caching (up to 90% cost reduction and
        85% latency reduction on cached hits).

        For GPT and other models, uses plain string content.

        Dynamically routes to ITSM Engineering skill when user intent matches
        ITSM-related keywords (ServiceNow, Jira, incident, ticket fix, etc.).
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

        # ─── Dynamic ITSM skill routing ───────────────────────────────────
        itsm_skill = self._detect_itsm_skill_override(request)
        if itsm_skill:
            prompt_content = ClaudeSkillLoader.load_skill(itsm_skill)
            logger.info(
                "[ITSM_ROUTING] Loaded ITSM skill '%s' - %d characters",
                itsm_skill,
                len(prompt_content),
            )
            # Record the active skill on the request so downstream services
            # (workflow matcher / plan parser) can apply skill-specific
            # behaviour without re-running the keyword detection.
            try:
                request.active_skill = itsm_skill
            except Exception:  # pragma: no cover - defensive only
                logger.debug("Could not set active_skill on request", exc_info=True)
        else:
            prompt_content = load_journey_builder_skill(mode=journey_mode)
            logger.info(
                "Loaded Journey Builder skill in '%s' mode - %d characters",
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
