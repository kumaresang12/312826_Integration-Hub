"""
Conversation Builder Service (ABSTRACT / DISABLED)
==================================================

This module previously handled non-deterministic ITSM ticket-browsing flows
on the backend — it called the ITSM orchestrator agent / ServiceNow to list,
fetch and present incidents, and brokered handoffs into the ITSM journey.

All ITSM conversational handling — ticket browse, ticket status, and the
ticket-resolve handoff — has been moved to the Canvas frontend. The backend
no longer talks to ServiceNow from this module, and ``ITSM_AGENT_URL`` is no
longer read.

This file is kept as an abstract no-op shim so the existing call sites in
``journey_builder_service.py`` continue to compile and run without change.
Every public method returns a neutral "not handled" value, which causes the
journey builder to bypass the conversation-builder branch and route the
request through the normal skill classifier (``DocumentProcessor.detect_
skill_for_request``).

If you need to re-enable backend-side ITSM conversational flows in the
future, implement a concrete subclass of ``ConversationBuilderService`` and
register it in ``get_conversation_builder_service``.
"""

import logging
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from models.chat_completion import ChatCompletionRequest, ChatMessage

if TYPE_CHECKING:
    from models.tenant_config import TenantConfig

logger = logging.getLogger(__name__)


class ConversationBuilderService:
    """Abstract no-op conversation builder.

    Kept for backward compatibility with ``journey_builder_service.py``.
    All ITSM ticket conversation handling now lives on the Canvas frontend;
    this class deliberately does nothing on the server side so requests
    flow through to the normal skill routing.
    """

    def __init__(self) -> None:
        logger.info(
            "[CONVERSATION_BUILDER] Initialized as abstract no-op — all ITSM "
            "ticket flows are handled by the Canvas frontend.",
        )

    # ── Public API (no-op implementations) ────────────────────────────────

    async def classify_user_intent(
        self,
        request: ChatCompletionRequest,
        tenant_config: "TenantConfig",
    ) -> dict[str, Any]:
        """Return a neutral intent so the journey builder skips this branch."""
        return {"intent": "other", "confidence": 1.0}

    @staticmethod
    def is_ticket_related_intent(intent_result: dict[str, Any]) -> bool:
        """Always False — ticket flows are owned by the Canvas frontend."""
        return False

    def is_in_conversation_flow(self, messages: list[ChatMessage]) -> bool:
        """Always False — no backend-side conversation flow is active."""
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
        """Disabled — should never be invoked because the gating predicates
        (:meth:`is_ticket_related_intent`, :meth:`is_in_conversation_flow`)
        always return False. Implemented as an empty async generator so any
        accidental call is a harmless no-op.
        """
        logger.warning(
            "[CONVERSATION_BUILDER] handle_conversation_turn was invoked but "
            "the service is disabled — returning empty stream.",
        )
        if False:  # pragma: no cover - keeps this an async generator
            yield ""

    @staticmethod
    def detect_handoff_in_history(messages: list[ChatMessage]) -> str | None:
        """Always None — backend no longer emits or consumes SELECTED_TICKET
        handoff markers. The Canvas frontend manages ticket selection and
        sends explicit ``resolve INC...`` requests directly to the chat
        endpoint when the user opts to start a journey.
        """
        return None


# ── Singleton accessor ──────────────────────────────────────────────────────

_conversation_builder_instance: ConversationBuilderService | None = None


def get_conversation_builder_service() -> ConversationBuilderService:
    """Return the singleton (no-op) ConversationBuilderService instance."""
    global _conversation_builder_instance
    if _conversation_builder_instance is None:
        _conversation_builder_instance = ConversationBuilderService()
    return _conversation_builder_instance
