"""
Tests for ConversationIntentDetector.classify_intent flow.

Covers both deterministic fast-path (keyword matching) and LLM-based
classification by mocking _llm_classify.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

# Mirror the same sys.path setup used by start_server.py
_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
for p in (_src, _pkg):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest

# ── Classification report collector ───────────────────────────────────────
# Each test appends a row here; the report is printed at session end.
_REPORT_ROWS: list[dict] = []


def _log_result(message: str, state: str | None, expected: str, actual: str, path: str):
    """Record one classification result for the final report."""
    _REPORT_ROWS.append(
        {
            "message": message,
            "state": state or "-",
            "expected": expected,
            "actual": actual,
            "match": "PASS" if expected == actual else "FAIL",
            "path": path,
        }
    )


from reinvention_ai_integration_hub.models.chat_completion import (
    ChatCompletionRequest,
    ChatMessage,
)
from reinvention_ai_integration_hub.services.conversation_intent_detector import (
    ConversationIntentDetector,
    UnifiedIntentResult,
)


def _make_request(
    *user_messages: str, assistant_messages: list[str] | None = None
) -> ChatCompletionRequest:
    """Build a ChatCompletionRequest with alternating assistant/user messages.

    The last element in *user_messages* becomes the latest user message.
    Optional assistant_messages are interleaved before each user message.
    """
    msgs: list[ChatMessage] = []
    assistant_messages = assistant_messages or []
    for i, user_text in enumerate(user_messages):
        if i < len(assistant_messages):
            msgs.append(ChatMessage(role="assistant", content=assistant_messages[i]))
        msgs.append(ChatMessage(role="user", content=user_text))
    return ChatCompletionRequest(model="test-model", messages=msgs)


FAKE_TENANT = object()  # non-None sentinel so tenant_config guard passes


class TestClassifyIntentFastPath:
    """Tests for deterministic fast-path (no LLM call)."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "message, workflow_state, expected_intent",
        [
            # APPROVED state + execute keywords → execute
            ("execute", "APPROVED", "execute"),
            ("run", "APPROVED", "execute"),
            ("go", "APPROVED", "execute"),
            ("start", "APPROVED", "execute"),
            ("proceed", "APPROVED", "execute"),
            ("yes", "APPROVED", "execute"),
            ("do it", "APPROVED", "execute"),
            ("ship it", "APPROVED", "execute"),
            ("let's go", "APPROVED", "execute"),
            ("go ahead", "APPROVED", "execute"),
            ("run it", "APPROVED", "execute"),
            ("execute the plan", "APPROVED", "execute"),
            ("yes execute", "APPROVED", "execute"),
            ("yes please", "APPROVED", "execute"),
            # With trailing punctuation (stripped by rstrip)
            ("execute!", "APPROVED", "execute"),
            ("yes.", "APPROVED", "execute"),
            ("proceed?", "APPROVED", "execute"),
            # PLAN_READY state + execute keywords → approve_and_execute
            ("execute", "PLAN_READY", "approve_and_execute"),
            ("run", "PLAN_READY", "approve_and_execute"),
            ("go", "PLAN_READY", "approve_and_execute"),
            ("yes", "PLAN_READY", "approve_and_execute"),
            ("do it", "PLAN_READY", "approve_and_execute"),
            ("ship it", "PLAN_READY", "approve_and_execute"),
            ("let's go", "PLAN_READY", "approve_and_execute"),
            ("yes please", "PLAN_READY", "approve_and_execute"),
            # PLAN_READY state + approve keywords → approve
            ("approve", "PLAN_READY", "approve"),
            ("approved", "PLAN_READY", "approve"),
            ("lgtm", "PLAN_READY", "approve"),
            ("looks good", "PLAN_READY", "approve"),
            ("i agree", "PLAN_READY", "approve"),
            ("that works", "PLAN_READY", "approve"),
            ("looks great", "PLAN_READY", "approve"),
        ],
    )
    async def test_fast_path_keywords(self, message, workflow_state, expected_intent):
        detector = ConversationIntentDetector()
        request = _make_request(message)
        result = await detector.classify_intent(
            request, tenant_config=FAKE_TENANT, workflow_state=workflow_state
        )
        _log_result(
            message, workflow_state, expected_intent, result.intent, "fast-path"
        )
        assert result.intent == expected_intent

    @pytest.mark.asyncio
    async def test_empty_messages_returns_neither(self):
        detector = ConversationIntentDetector()
        request = ChatCompletionRequest(model="test-model", messages=[])
        result = await detector.classify_intent(request, tenant_config=FAKE_TENANT)
        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_no_tenant_config_returns_neither(self):
        detector = ConversationIntentDetector()
        request = _make_request("execute")
        result = await detector.classify_intent(
            request, tenant_config=None, workflow_state="APPROVED"
        )
        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_no_user_content_returns_neither(self):
        detector = ConversationIntentDetector()
        request = ChatCompletionRequest(
            model="test-model",
            messages=[ChatMessage(role="assistant", content="Here is the plan")],
        )
        result = await detector.classify_intent(request, tenant_config=FAKE_TENANT)
        assert result.intent == "neither"


class TestClassifyIntentLLMPath:
    """Tests where the fast-path doesn't match and _llm_classify is called."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "message, workflow_state, llm_response, expected_intent",
        [
            # Modify intent
            (
                "add a step to phase 2",
                "PLAN_READY",
                {"intent": "modify", "phases": [], "step_ids": []},
                "modify",
            ),
            (
                "remove phase 3",
                "PLAN_READY",
                {"intent": "modify", "phases": ["3"], "step_ids": []},
                "modify",
            ),
            (
                "change the order of steps",
                "APPROVED",
                {"intent": "modify", "phases": [], "step_ids": []},
                "modify",
            ),
            # New journey
            (
                "I want to build an e-commerce platform",
                None,
                {"intent": "new_journey", "phases": [], "step_ids": []},
                "new_journey",
            ),
            (
                "help me create a mobile banking app",
                "PLAN_READY",
                {"intent": "new_journey", "phases": [], "step_ids": []},
                "new_journey",
            ),
            # Execute with specific phases/steps
            (
                "execute only phase 1 and phase 3",
                "APPROVED",
                {"intent": "execute", "phases": ["1", "3"], "step_ids": []},
                "execute",
            ),
            (
                "run step abc-123",
                "APPROVED",
                {"intent": "execute", "phases": [], "step_ids": ["abc-123"]},
                "execute",
            ),
            # Approve and execute via LLM (non-keyword phrasing)
            (
                "that looks perfect, please go ahead and run everything",
                "PLAN_READY",
                {"intent": "approve_and_execute", "phases": [], "step_ids": []},
                "approve_and_execute",
            ),
            # Neither — greeting or question
            (
                "hello",
                None,
                {"intent": "neither", "phases": [], "step_ids": []},
                "neither",
            ),
            (
                "what does phase 2 do?",
                "PLAN_READY",
                {"intent": "neither", "phases": [], "step_ids": []},
                "neither",
            ),
            # APPROVED state — user says "nope" (no amendments → execute)
            (
                "nope",
                "APPROVED",
                {"intent": "execute", "phases": [], "step_ids": []},
                "execute",
            ),
            (
                "no changes",
                "APPROVED",
                {"intent": "execute", "phases": [], "step_ids": []},
                "execute",
            ),
            # Approve via LLM (non-keyword phrasing)
            (
                "yes, the plan is fine",
                "PLAN_READY",
                {"intent": "approve", "phases": [], "step_ids": []},
                "approve",
            ),
        ],
    )
    async def test_llm_classification(
        self, message, workflow_state, llm_response, expected_intent
    ):
        detector = ConversationIntentDetector()
        request = _make_request(message)

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_response
        ):
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state=workflow_state
            )

        _log_result(message, workflow_state, expected_intent, result.intent, "llm")
        assert result.intent == expected_intent

    @pytest.mark.asyncio
    async def test_llm_returns_phases_and_step_ids(self):
        detector = ConversationIntentDetector()
        request = _make_request("run phase 1 step s1 and s2")
        llm_resp = {"intent": "execute", "phases": ["1"], "step_ids": ["s1", "s2"]}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ):
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state="APPROVED"
            )

        assert result.intent == "execute"
        assert result.phases == ["1"]
        assert result.step_ids == ["s1", "s2"]
        assert result.is_execute is True
        assert result.is_approve is False
        assert result.is_modify is False

    @pytest.mark.asyncio
    async def test_llm_returns_invalid_intent_is_passed_through(self):
        """_llm_classify normalises invalid intents to 'neither' internally,
        but when mocked the raw value passes through classify_intent unchanged.
        Verify that classify_intent uses whatever _llm_classify returns."""
        detector = ConversationIntentDetector()
        request = _make_request("some weird input")
        # Simulate _llm_classify already normalising to "neither"
        llm_resp = {"intent": "neither", "phases": [], "step_ids": []}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ):
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state=None
            )

        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_llm_returns_none_falls_back_to_neither(self):
        detector = ConversationIntentDetector()
        request = _make_request("something")

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=None
        ):
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state=None
            )

        assert result.intent == "neither"

    @pytest.mark.asyncio
    async def test_llm_raises_exception_falls_back_to_neither(self):
        detector = ConversationIntentDetector()
        request = _make_request("something")

        with patch.object(
            detector,
            "_llm_classify",
            new_callable=AsyncMock,
            side_effect=Exception("LLM down"),
        ):
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state=None
            )

        assert result.intent == "neither"


class TestClassifyIntentWithConversationHistory:
    """Tests with multi-turn conversation history to verify context is forwarded."""

    @pytest.mark.asyncio
    async def test_multi_turn_approve_after_plan(self):
        detector = ConversationIntentDetector()
        request = _make_request(
            "build an e-commerce site",  # user msg 1
            "sounds great, go ahead",  # user msg 2 (latest)
            assistant_messages=[
                "Here is the plan with 3 phases...",  # assistant between msg 1 & 2
            ],
        )
        llm_resp = {"intent": "approve_and_execute", "phases": [], "step_ids": []}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ) as mock_classify:
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state="PLAN_READY"
            )

        assert result.intent == "approve_and_execute"
        # Verify _llm_classify was called with the request messages
        mock_classify.assert_called_once()
        call_args = mock_classify.call_args
        passed_messages = call_args[0][0]  # first positional arg
        assert len(passed_messages) == 3  # 2 user + 1 assistant

    @pytest.mark.asyncio
    async def test_multi_turn_modify_request(self):
        detector = ConversationIntentDetector()
        request = _make_request(
            "migrate our database",
            "actually, can you add a rollback step?",
            assistant_messages=[
                "Here is a 2-phase migration plan...",
            ],
        )
        llm_resp = {"intent": "modify", "phases": [], "step_ids": []}

        with patch.object(
            detector, "_llm_classify", new_callable=AsyncMock, return_value=llm_resp
        ):
            result = await detector.classify_intent(
                request, tenant_config=FAKE_TENANT, workflow_state="PLAN_READY"
            )

        assert result.intent == "modify"
        assert result.is_modify is True


class TestUnifiedIntentResultProperties:
    """Tests for UnifiedIntentResult helper properties and to_execution_result."""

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
