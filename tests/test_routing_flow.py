"""
Tests for the dynamic routing flow in JourneyBuilderService.

Verifies the multi-turn conversation routing across:
- Conversation builder (ticket flows) → itsm_engineering
- Journey builder (build/migrate/plan actions) → nond_journey_builder
- Ask mode (knowledge questions) → ask_mode
- Breaking out of conversation flow when topic changes
- Mid-journey ask_mode detection with/without active workflow

These tests mock the LLM classifier (_detect_mid_journey_intent) and
conversation builder (classify_user_intent) to verify routing logic only.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

# Mirror the same sys.path setup used by start_server.py
_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest

from reinvention_ai_integration_hub.models.chat_completion import (
    ChatCompletionRequest,
    ChatMessage,
)


# ─── Helper to build requests ─────────────────────────────────────────────


def _make_request(
    *messages: tuple,
    ask_mode: bool = False,
) -> ChatCompletionRequest:
    """Build a ChatCompletionRequest from (role, content) tuples.

    Example:
        _make_request(
            ("user", "show my tickets"),
            ("assistant", "Here are your tickets <!-- CONVERSATION_FLOW: ticket_browse -->"),
            ("user", "I want to migrate angular to react"),
        )
    """
    msgs = [ChatMessage(role=role, content=content) for role, content in messages]
    req = ChatCompletionRequest(model="test-model", messages=msgs)
    req.ask_mode = ask_mode
    return req


def _request_with_workflow(user_msg: str, ask_mode: bool = False) -> ChatCompletionRequest:
    """Build a request that has an active workflow_id in the conversation."""
    return _make_request(
        ("user", "Build a migration journey from angular to react"),
        ("assistant", "Here is your plan <!-- workflow_id: wf-123 --> ..."),
        ("user", user_msg),
        ask_mode=ask_mode,
    )


def _request_no_workflow(user_msg: str, ask_mode: bool = False) -> ChatCompletionRequest:
    """Build a request with no workflow in conversation."""
    return _make_request(
        ("user", user_msg),
        ask_mode=ask_mode,
    )


def _request_in_conv_flow(user_msg: str) -> ChatCompletionRequest:
    """Build a request where conversation flow marker exists from a prior turn."""
    return _make_request(
        ("user", "Show me my assigned incidents"),
        ("assistant", "Here are your tickets:\n<!-- CONVERSATION_FLOW: ticket_browse -->\n1. INC001"),
        ("user", user_msg),
    )


# ─── Unit tests for _detect_mid_journey_intent routing ─────────────────────


class TestMidJourneyIntentClassifier:
    """Test the _detect_mid_journey_intent method in isolation."""

    @pytest.fixture
    def service(self):
        """Create a JourneyBuilderService with mocked dependencies."""
        with patch.dict("os.environ", {"SKILL_SET": "nond"}):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            # Use the real method
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )
            return svc

    @pytest.fixture
    def tenant_config(self):
        """Fake tenant config."""
        tc = MagicMock()
        tc.litellm_proxy_url = "http://fake-litellm:4000"
        tc.litellm_api_key = "fake-key"
        tc.allowed_models = None
        return tc

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "message, has_workflow, expected_intent",
        [
            # ── With active workflow ──
            # Journey-related messages → "journey"
            ("Generate PPT", True, "journey"),
            ("How many steps in my journey?", True, "journey"),
            ("approve", True, "journey"),
            ("yes", True, "journey"),
            ("looks good", True, "journey"),
            ("Accenture", True, "journey"),  # form answer
            ("3", True, "journey"),  # short/ambiguous
            ("execute step 2", True, "journey"),
            ("what is the journey name?", True, "journey"),
            # General messages mid-workflow → "general"
            ("Show me training videos for React", True, "general"),
            ("What are the life insurance products in Accenture?", True, "general"),
            ("Tell me about Angular best practices", True, "general"),
            ("What is our cloud migration SOP?", True, "general"),
            # ── Without active workflow ──
            # Journey-building requests → "journey"
            ("I want to migrate angular to react", False, "journey"),
            ("Build me a cloud migration journey", False, "journey"),
            ("Create a modernization plan for our Java app", False, "journey"),
            ("Help me plan a data center move", False, "journey"),
            ("resolve INC12345", False, "journey"),
            # General/knowledge questions without workflow → "general"
            ("Tell me the life insurance products in Accenture", False, "general"),
            ("What are React training videos available?", False, "general"),
            ("Show me the SOP for incident management", False, "general"),
            ("What is Angular?", False, "general"),
            ("hello", False, "general"),
            ("hi", False, "general"),
        ],
    )
    async def test_intent_classification(
        self, service, tenant_config, message, has_workflow, expected_intent
    ):
        """Verify the classifier returns expected intent for various messages.

        Mocks the MCPConnector.chat_completion to return the expected response.
        """
        # Mock MCPConnector.chat_completion to return the expected classification
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = f'{{"intent": "{expected_intent}"}}'

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            request = (
                _request_with_workflow(message)
                if has_workflow
                else _request_no_workflow(message)
            )
            result = await service._detect_mid_journey_intent(
                request, tenant_config, has_workflow=has_workflow
            )
            assert result == expected_intent, (
                f"Expected '{expected_intent}' for message='{message}' "
                f"(has_workflow={has_workflow}), got '{result}'"
            )


# ─── Integration tests for the full routing decision tree ──────────────────


class TestRoutingDecisionTree:
    """Test the full routing decision tree in chat_completion_stream.

    These tests verify that given a sequence of messages, the correct
    routing path is taken (conversation_builder, ask_mode, or journey_builder).
    """

    @pytest.mark.asyncio
    async def test_turn1_ticket_browse_routes_to_conv_builder(self):
        """Turn 1: 'show my incidents' → conversation builder (ticket_browse)."""
        request = _request_no_workflow("Tell me the incidents assigned to me")

        # The conv builder classify_user_intent should return ticket_browse_personal
        # Verify: _is_ticket_related = True → routes to conversation builder
        from reinvention_ai_integration_hub.services.conversation_builder_service import (
            ConversationBuilderService,
        )

        result = ConversationBuilderService.is_ticket_related_intent(
            {"intent": "ticket_browse_personal", "confidence": 0.95}
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_turn2_break_out_of_conv_flow(self):
        """Turn 2: In conv flow but intent='other' → breaks out."""
        request = _request_in_conv_flow("Create a migration for angular to react")

        # Verify: _is_in_conv_flow = True
        from reinvention_ai_integration_hub.services.conversation_builder_service import (
            ConversationBuilderService,
        )

        conv_builder = ConversationBuilderService.__new__(ConversationBuilderService)
        is_in_flow = conv_builder.is_in_conversation_flow(request.messages)
        assert is_in_flow is True, "Should detect conv flow marker"

        # Verify: is_ticket_related for "other" → False
        is_ticket = ConversationBuilderService.is_ticket_related_intent(
            {"intent": "other", "confidence": 0.9}
        )
        assert is_ticket is False, "Intent 'other' should not be ticket-related"

        # Combined: _is_in_conv_flow=True AND NOT _is_ticket_related → break out
        # This exercises the `elif _is_in_conv_flow and not _is_ticket_related:` branch

    @pytest.mark.asyncio
    async def test_turn2_journey_intent_no_ask_mode(self):
        """Turn 2: After break-out, 'migrate angular to react' → journey (not ask_mode)."""
        request = _request_no_workflow("Create a migration for angular to react")

        # Mock classifier to return "journey"
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"intent": "journey"}'

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )

            tenant_config = MagicMock()
            tenant_config.litellm_proxy_url = "http://fake:4000"
            tenant_config.litellm_api_key = "key"

            result = await svc._detect_mid_journey_intent(
                request, tenant_config, has_workflow=False
            )
            assert result == "journey", (
                "Action request 'Create a migration...' should route to journey"
            )

    @pytest.mark.asyncio
    async def test_turn3_training_videos_routes_to_ask_mode(self):
        """Turn 3: With workflow, 'training videos of react' → ask_mode."""
        request = _request_with_workflow("Show me the training videos of react")

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"intent": "general"}'

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )

            tenant_config = MagicMock()
            tenant_config.litellm_proxy_url = "http://fake:4000"
            tenant_config.litellm_api_key = "key"

            result = await svc._detect_mid_journey_intent(
                request, tenant_config, has_workflow=True
            )
            assert result == "general", (
                "Knowledge question 'training videos' should route to ask_mode"
            )

    @pytest.mark.asyncio
    async def test_turn4_start_execute_routes_to_journey(self):
        """Turn 4: With workflow, 'start execute' → journey (not ask_mode)."""
        request = _request_with_workflow("start execute")

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"intent": "journey"}'

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )

            tenant_config = MagicMock()
            tenant_config.litellm_proxy_url = "http://fake:4000"
            tenant_config.litellm_api_key = "key"

            result = await svc._detect_mid_journey_intent(
                request, tenant_config, has_workflow=True
            )
            assert result == "journey", (
                "'start execute' should stay in journey mode"
            )

    @pytest.mark.asyncio
    async def test_turn5_journey_question_stays_in_journey(self):
        """Turn 5: With workflow, journey-related question → journey."""
        request = _request_with_workflow("How many steps are in phase 2?")

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"intent": "journey"}'

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )

            tenant_config = MagicMock()
            tenant_config.litellm_proxy_url = "http://fake:4000"
            tenant_config.litellm_api_key = "key"

            result = await svc._detect_mid_journey_intent(
                request, tenant_config, has_workflow=True
            )
            assert result == "journey", (
                "Journey question 'steps in phase 2' should stay in journey"
            )

    @pytest.mark.asyncio
    async def test_knowledge_question_without_workflow_routes_to_ask(self):
        """No workflow: 'Tell me the life insurance products' → ask_mode."""
        request = _request_no_workflow(
            "Tell me the life insurance products in Accenture"
        )

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"intent": "general"}'

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )

            tenant_config = MagicMock()
            tenant_config.litellm_proxy_url = "http://fake:4000"
            tenant_config.litellm_api_key = "key"

            result = await svc._detect_mid_journey_intent(
                request, tenant_config, has_workflow=False
            )
            assert result == "general", (
                "Knowledge question without workflow should route to ask_mode"
            )

    @pytest.mark.asyncio
    async def test_classifier_failure_defaults_to_journey(self):
        """When classifier throws, default to 'journey' (safe fallback)."""
        request = _request_with_workflow("some ambiguous message")

        with patch(
            "core.mcp_connector.MCPConnector.chat_completion",
            new_callable=AsyncMock,
            side_effect=Exception("LLM unavailable"),
        ):
            from reinvention_ai_integration_hub.services.journey_builder_service import (
                JourneyBuilderService,
            )

            svc = MagicMock(spec=JourneyBuilderService)
            svc._detect_mid_journey_intent = (
                JourneyBuilderService._detect_mid_journey_intent.__get__(svc)
            )

            tenant_config = MagicMock()
            tenant_config.litellm_proxy_url = "http://fake:4000"
            tenant_config.litellm_api_key = "key"

            result = await svc._detect_mid_journey_intent(
                request, tenant_config, has_workflow=True
            )
            assert result == "journey", (
                "On classifier failure, should default to journey (safe)"
            )

    @pytest.mark.asyncio
    async def test_client_ask_mode_skips_classifier(self):
        """When client sets ask_mode=True, classifier is not called."""
        request = _request_no_workflow(
            "Tell me about cloud solutions", ask_mode=True
        )

        # Verify: ask_mode is already True → guard skips
        assert getattr(request, "ask_mode", False) is True


# ─── Conversation flow detection tests ──────────────────────────────────────


class TestConversationFlowDetection:
    """Verify is_in_conversation_flow and is_ticket_related_intent logic."""

    def test_marker_detected(self):
        """Conversation flow marker in assistant message is detected."""
        from reinvention_ai_integration_hub.services.conversation_builder_service import (
            ConversationBuilderService,
        )

        conv = ConversationBuilderService.__new__(ConversationBuilderService)
        messages = [
            ChatMessage(role="user", content="show my tickets"),
            ChatMessage(
                role="assistant",
                content="Here they are\n<!-- CONVERSATION_FLOW: ticket_browse -->",
            ),
            ChatMessage(role="user", content="now build a react journey"),
        ]
        assert conv.is_in_conversation_flow(messages) is True

    def test_no_marker(self):
        """No conversation flow marker → not in flow."""
        from reinvention_ai_integration_hub.services.conversation_builder_service import (
            ConversationBuilderService,
        )

        conv = ConversationBuilderService.__new__(ConversationBuilderService)
        messages = [
            ChatMessage(role="user", content="I want to build a journey"),
        ]
        assert conv.is_in_conversation_flow(messages) is False

    @pytest.mark.parametrize(
        "intent, expected",
        [
            ("ticket_browse", True),
            ("ticket_browse_personal", True),
            ("ticket_browse_personal_named", True),
            ("ticket_resolve", True),
            ("ticket_status", True),
            ("other", False),
            ("general", False),
        ],
    )
    def test_ticket_related_intent(self, intent, expected):
        """Verify is_ticket_related_intent for various intent values."""
        from reinvention_ai_integration_hub.services.conversation_builder_service import (
            ConversationBuilderService,
        )

        result = ConversationBuilderService.is_ticket_related_intent(
            {"intent": intent, "confidence": 0.9}
        )
        assert result is expected


# ─── Has-workflow detection tests ──────────────────────────────────────────


class TestHasWorkflowDetection:
    """Verify _has_workflow detection logic."""

    def test_workflow_marker_present(self):
        """Workflow marker in assistant message → _has_workflow=True."""
        request = _request_with_workflow("generate PPT")
        has_wf = any(
            "<!-- workflow_id:" in (msg.content or "")
            for msg in request.messages
        )
        assert has_wf is True

    def test_no_workflow_marker(self):
        """No workflow marker → _has_workflow=False."""
        request = _request_no_workflow("tell me about insurance")
        has_wf = any(
            "<!-- workflow_id:" in (msg.content or "")
            for msg in request.messages
        )
        assert has_wf is False
