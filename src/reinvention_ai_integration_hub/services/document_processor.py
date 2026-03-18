"""
Document Processor
Handles document retrieval, processing, and injection into chat context.

Extracted from JourneyBuilderService for single responsibility.
"""

import logging
from typing import TYPE_CHECKING, Optional

from fastapi import HTTPException
from helpers.claude_skill_loader import load_journey_builder_skill
from models.chat_completion import ChatCompletionRequest, ChatMessage
from services.document_retrieval_service import get_document_retrieval_service

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Handles document retrieval, formatting, and context injection."""

    def __init__(self):
        self.document_service = get_document_retrieval_service()

    def inject_passthrough_prompt(self, request: ChatCompletionRequest) -> None:
        """Inject MCP passthrough system prompt into the request messages"""
        if not request.messages:
            return

        journey_mode = getattr(request, "journey_builder_mode", "conversational")
        if journey_mode not in ["conversational", "form"]:
            logger.warning(
                f"Invalid journey_builder_mode '{journey_mode}', defaulting to 'conversational'"
            )
            journey_mode = "conversational"

        prompt_content = load_journey_builder_skill(mode=journey_mode)
        logger.info(
            f"Loaded Journey Builder skill in '{journey_mode}' mode - {len(prompt_content)} characters"
        )

        # Detect Turn 1 (first user message) and append a focused reminder
        user_msg_count = sum(1 for msg in request.messages if msg.role == "user")
        if user_msg_count <= 1:
            prompt_content += (
                "\n\n"
                "━━━ TURN 1 REMINDER (THIS IS THE USER'S FIRST MESSAGE) ━━━\n"
                "Your response MUST begin with a warm welcome message (1-2 sentences "
                "greeting the user). This applies even if you called an MCP tool — "
                "the tool provides plan data, but you MUST still greet the user before "
                "presenting the plan. NEVER start with 'Here is your journey plan'."
            )
            logger.info("Appended Turn 1 welcome-message reminder to system prompt")

        has_system_msg = any(msg.role == "system" for msg in request.messages)

        if has_system_msg:
            for msg in request.messages:
                if msg.role == "system":
                    msg.content = f"{msg.content or ''}\n\n{prompt_content}"
                    break
        else:
            system_msg = ChatMessage(role="system", content=prompt_content)
            request.messages.insert(0, system_msg)

        logger.info(f"Injected Journey Builder prompt (mode: {journey_mode})")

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

            total_content_size = sum(len(msg.content or "") for msg in request.messages)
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
