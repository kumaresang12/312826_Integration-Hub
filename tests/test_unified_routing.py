"""
Tests for the unified routing classifier (classify_unified_intent).

Verifies state-constraint enforcement and LLM classification routing.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest

from reinvention_ai_integration_hub.models.chat_completion import (
    ChatMessage,
)
from reinvention_ai_integration_hub.services.conversation_intent_detector import (
    ConversationIntentDetector,
    UnifiedIntentResult,
    UnifiedRoutingResult,
)

FAKE_TENANT = object()


def _make_messages(*user_messages: str, assistant_messages: list[str] | None = None) -> list[ChatMessage]:
    """Build a list of ChatMessages with alternating assistant/user messages."""
    msgs: list[ChatMessage] = []
    assistant_messages = assistant_messages or []
    for i, user_text in enumerate(user_messages):
        if i < len(assistant_messages):
            msgs.append(ChatMessage(role="assistant", content=assistant_messages[i]))
        msgs.append(ChatMessage(role="user", content=user_text))
    return msgs


class TestUnifiedRoutingResultProperties:
    """Tests for UnifiedRoutingResult helper properties."""

    def test_workflow_query_properties(self):
        r = UnifiedRoutingResult(intent="workflow_query")
        assert r.is_workflow_ask_mode is True
        assert r.is_mid_journey_query is False
        assert r.is_planning_action is False

    def test_execute_properties(self):
        r = UnifiedRoutingResult(intent="execute")
        assert r.is_execute is True
        assert r.is_approve is False
        assert r.is_planning_action is True

    def test_approve_and_execute_properties(self):
        r = UnifiedRoutingResult(intent="approve_and_execute")
        assert r.is_execute is True
        assert r.is_approve is True
        assert r.is_planning_action is True

    def test_ppt_request_properties(self):
        r = UnifiedRoutingResult(intent="ppt_request")
        assert r.is_ppt_request is True
        assert r.is_mid_journey_query is True
        assert r.is_planning_action is False

    def test_journey_status_properties(self):
        r = UnifiedRoutingResult(intent="journey_status")
        assert r.is_journey_status is True
        assert r.is_mid_journey_query is True

    def test_phase_output_query_properties(self):
        r = UnifiedRoutingResult(intent="phase_output_query")
        assert r.is_phase_output_query is True
        assert r.is_mid_journey_query is True

    def test_new_journey_properties(self):
        r = UnifiedRoutingResult(intent="new_journey")
        assert r.is_new_journey is True
        assert r.is_planning_action is False

    def test_to_unified_intent_result(self):
        r = UnifiedRoutingResult(intent="execute", phases=["1"], step_ids=["s1"])
        legacy = r.to_unified_intent_result()
        assert legacy.intent == "execute"
        assert legacy.phases == ["1"]
        assert legacy.step_ids == ["s1"]

    def test_to_unified_intent_result_maps_unknown(self):
        r = UnifiedRoutingResult(intent="workflow_query")
        legacy = r.to_unified_intent_result()
        # "workflow_query" is not in UnifiedIntentResult.VALID_INTENTS → "neither"
        assert legacy.intent == "neither"


class TestValidateIntentForState:
    """Tests for _validate_intent_for_state post-validation."""

    def test_no_workflow_blocks_planning_intents(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "execute", workflow_state=None, has_execution_data=False
        )
        assert result == "neither"

    def test_no_workflow_allows_new_journey(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "new_journey", workflow_state=None, has_execution_data=False
        )
        assert result == "new_journey"

    def test_no_workflow_blocks_general(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "general", workflow_state=None, has_execution_data=False
        )
        assert result == "neither"

    def test_plan_ready_blocks_execute(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "execute", workflow_state="PLAN_READY", has_execution_data=False
        )
        assert result == "neither"

    def test_plan_ready_allows_ppt_request(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "ppt_request", workflow_state="PLAN_READY", has_execution_data=False
        )
        assert result == "ppt_request"

    def test_plan_ready_blocks_general(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "general", workflow_state="PLAN_READY", has_execution_data=False
        )
        assert result == "neither"

    def test_plan_ready_allows_approve(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "approve", workflow_state="PLAN_READY", has_execution_data=False
        )
        assert result == "approve"

    def test_plan_ready_allows_modify(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "modify", workflow_state="PLAN_READY", has_execution_data=False
        )
        assert result == "modify"

    def test_approved_no_exec_data_allows_ppt(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "ppt_request", workflow_state="APPROVED", has_execution_data=False
        )
        assert result == "ppt_request"

    def test_approved_no_exec_data_blocks_general(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "general", workflow_state="APPROVED", has_execution_data=False
        )
        assert result == "neither"

    def test_approved_no_exec_data_blocks_journey_status(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "journey_status", workflow_state="APPROVED", has_execution_data=False
        )
        assert result == "neither"

    def test_approved_no_exec_data_converts_approve_to_execute(self):
        """If LLM says 'approve' but state is APPROVED, force to 'execute'."""
        result = ConversationIntentDetector._validate_intent_for_state(
            "approve", workflow_state="APPROVED", has_execution_data=False
        )
        assert result == "execute"

    def test_approved_with_exec_data_allows_ppt(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "ppt_request", workflow_state="APPROVED", has_execution_data=True
        )
        assert result == "ppt_request"

    def test_approved_with_exec_data_allows_journey_status(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "journey_status", workflow_state="APPROVED", has_execution_data=True
        )
        assert result == "journey_status"

    def test_complete_blocks_planning_actions(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "execute", workflow_state="COMPLETE", has_execution_data=True
        )
        assert result == "workflow_query"

    def test_complete_blocks_approve(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "approve", workflow_state="COMPLETE", has_execution_data=True
        )
        assert result == "workflow_query"

    def test_complete_blocks_general(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "general", workflow_state="COMPLETE", has_execution_data=True
        )
        assert result == "workflow_query"

    def test_complete_allows_ppt_request(self):
        result = ConversationIntentDetector._validate_intent_for_state(
            "ppt_request", workflow_state="COMPLETE", has_execution_data=True
        )
        assert result == "ppt_request"


class TestClassifyUnifiedIntentLLMPath:
    """Tests for the unified classifier with mocked LLM responses."""

    @pytest.mark.asyncio
    async def test_no_messages_returns_neither(self):
        detector = ConversationIntentDetector()
        result = await detector.classify_unified_intent(
            messages=[], tenant_config=FAKE_TENANT
        )
        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_no_tenant_config_returns_neither(self):
        detector = ConversationIntentDetector()
        msgs = _make_messages("execute")
        result = await detector.classify_unified_intent(
            messages=msgs, tenant_config=None
        )
        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_no_user_message_returns_neither(self):
        detector = ConversationIntentDetector()
        msgs = [ChatMessage(role="assistant", content="Here is the plan")]
        result = await detector.classify_unified_intent(
            messages=msgs, tenant_config=FAKE_TENANT
        )
        assert result.intent == "neither"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "message, wf_state, has_exec, llm_intent, expected",
        [
            # No workflow — general question falls through to neither
            ("what is cloud migration?", None, False, "neither", "neither"),
            # No workflow — new journey
            ("build me an e-commerce app", None, False, "new_journey", "new_journey"),
            # PLAN_READY — approve
            ("looks good", "PLAN_READY", False, "approve", "approve"),
            # PLAN_READY — approve and execute
            ("yes run it", "PLAN_READY", False, "approve_and_execute", "approve_and_execute"),
            # PLAN_READY — modify
            ("add a step", "PLAN_READY", False, "modify", "modify"),
            # PLAN_READY — review
            ("show me the steps", "PLAN_READY", False, "review", "review"),
            # APPROVED — execute
            ("execute", "APPROVED", False, "execute", "execute"),
            # APPROVED with exec data — journey_status
            ("what's the status?", "APPROVED", True, "journey_status", "journey_status"),
            # APPROVED with exec data — ppt_request
            ("generate ppt", "APPROVED", True, "ppt_request", "ppt_request"),
            # APPROVED with exec data — phase_output_query
            ("what was phase 1 output?", "APPROVED", True, "phase_output_query", "phase_output_query"),
            # COMPLETE — workflow_query
            ("what happened in phase 1?", "COMPLETE", True, "workflow_query", "workflow_query"),
            # COMPLETE — ppt_request
            ("generate a presentation", "COMPLETE", True, "ppt_request", "ppt_request"),
            # COMPLETE — general question falls through to neither
            ("hello", "COMPLETE", True, "neither", "neither"),
            # State constraint — ppt_request allowed in PLAN_READY (no exec data needed)
            ("generate ppt", "PLAN_READY", False, "ppt_request", "ppt_request"),
            # State constraint violation — LLM returns execute for no workflow
            ("execute it", None, False, "execute", "neither"),
            # State constraint — APPROVED no exec data, LLM says approve → force execute
            ("approve", "APPROVED", False, "approve", "execute"),
            # State constraint — COMPLETE, LLM says execute → force workflow_query
            ("run it", "COMPLETE", True, "execute", "workflow_query"),
        ],
    )
    async def test_llm_classification_with_state_validation(
        self, message, wf_state, has_exec, llm_intent, expected
    ):
        detector = ConversationIntentDetector()
        msgs = _make_messages(message)
        llm_response = {"intent": llm_intent, "phases": [], "step_ids": []}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_response
        ):
            result = await detector.classify_unified_intent(
                messages=msgs,
                tenant_config=FAKE_TENANT,
                workflow_state=wf_state,
                has_execution_data=has_exec,
            )

        assert result.intent == expected, (
            f"For message='{message}', state={wf_state}, has_exec={has_exec}: "
            f"expected '{expected}' but got '{result.intent}'"
        )

    @pytest.mark.asyncio
    async def test_llm_failure_returns_neither(self):
        detector = ConversationIntentDetector()
        msgs = _make_messages("execute")

        with patch.object(
            detector,
            "_llm_classify",
            new_callable=AsyncMock,
            side_effect=Exception("LLM down"),
        ):
            result = await detector.classify_unified_intent(
                messages=msgs,
                tenant_config=FAKE_TENANT,
                workflow_state="APPROVED",
                has_execution_data=False,
            )

        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_llm_returns_none_falls_back_to_neither(self):
        detector = ConversationIntentDetector()
        msgs = _make_messages("something")

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=None
        ):
            result = await detector.classify_unified_intent(
                messages=msgs,
                tenant_config=FAKE_TENANT,
                workflow_state="PLAN_READY",
            )

        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_phases_and_step_ids_passed_through(self):
        detector = ConversationIntentDetector()
        msgs = _make_messages("run phase 1 step s1 and s2")
        llm_resp = {"intent": "execute", "phases": ["1"], "step_ids": ["s1", "s2"]}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ):
            result = await detector.classify_unified_intent(
                messages=msgs,
                tenant_config=FAKE_TENANT,
                workflow_state="APPROVED",
                has_execution_data=False,
            )

        assert result.intent == "execute"
        assert result.phases == ["1"]
        assert result.step_ids == ["s1", "s2"]

    @pytest.mark.asyncio
    async def test_form_context_influences_prompt(self):
        """Verify has_active_form is passed and the LLM can return 'neither' for form answers."""
        detector = ConversationIntentDetector()
        msgs = _make_messages("AWS")  # Short form-like answer
        llm_resp = {"intent": "neither", "phases": [], "step_ids": []}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ) as mock_classify:
            result = await detector.classify_unified_intent(
                messages=msgs,
                tenant_config=FAKE_TENANT,
                workflow_state="PLAN_READY",
                has_execution_data=False,
                has_active_form=True,
            )

        assert result.intent == "neither"
        # Verify the system prompt was called (contains form context)
        mock_classify.assert_called_once()
        system_prompt = mock_classify.call_args[0][1]  # second positional arg
        assert "FORM CONTEXT" in system_prompt

    @pytest.mark.asyncio
    async def test_unified_classifier_receives_locale(self):
        detector = ConversationIntentDetector()
        msgs = _make_messages("ausführen")
        llm_resp = {"intent": "execute", "phases": [], "step_ids": []}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ) as mock_classify:
            result = await detector.classify_unified_intent(
                messages=msgs,
                tenant_config=FAKE_TENANT,
                workflow_state="APPROVED",
                has_execution_data=False,
                locale="de",
            )

        assert result.intent == "execute"
        assert mock_classify.call_args.kwargs.get("locale") == "de"


class TestUnifiedIntentResultProperties:
    """Tests for UnifiedIntentResult helper properties and to_execution_result."""

    def test_no_changes_prompt_does_not_bias_execute(self):
        detector = ConversationIntentDetector()

        plan_ready_constraints = detector._build_unified_state_constraints(
            workflow_state="PLAN_READY",
            has_execution_data=False,
            execution_progress=None,
            has_active_form=False,
        )
        assert "then 'yes', 'y', 'yes please', 'proceed', 'go ahead', 'sure', 'ok' → 'modify'" in plan_ready_constraints
        assert "declining modifications, meaning they are satisfied with the plan" in plan_ready_constraints

        system_prompt = detector._build_unified_system_prompt("dummy constraints")
        assert "dummy constraints" in system_prompt
        assert (
            'Examples: "looks good", "approved", "lgtm", "I agree", "that works", "yes", "proceed", "go ahead", "sure"'
            not in system_prompt
        )
        assert "context-dependent" in system_prompt

    def test_approve_properties(self):
        r = UnifiedIntentResult(intent="approve")
        assert r.is_approve is True
        assert r.is_execute is False
        assert r.is_modify is False

    def test_approve_and_execute_properties(self):
        r = UnifiedIntentResult(intent="approve_and_execute")
        assert r.is_approve is True
        assert r.is_execute is True
        assert r.is_modify is False

    def test_execute_properties(self):
        r = UnifiedIntentResult(intent="execute")
        assert r.is_approve is False
        assert r.is_execute is True
        assert r.is_modify is False

    def test_modify_properties(self):
        r = UnifiedIntentResult(intent="modify")
        assert r.is_approve is False
        assert r.is_execute is False
        assert r.is_modify is True

    def test_neither_properties(self):
        r = UnifiedIntentResult(intent="neither")
        assert r.is_approve is False
        assert r.is_execute is False
        assert r.is_modify is False

    def test_to_execution_result(self):
        r = UnifiedIntentResult(intent="execute", phases=["1", "2"], step_ids=["s1"])
        er = r.to_execution_result()
        assert er.should_execute is True
        assert er.phases == ["1", "2"]
        assert er.step_ids == ["s1"]

    def test_to_execution_result_not_execute(self):
        r = UnifiedIntentResult(intent="approve")
        er = r.to_execution_result()
        assert er.should_execute is False
        assert er.phases == []
        assert er.step_ids == []
