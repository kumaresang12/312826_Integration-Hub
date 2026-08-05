import asyncio
import json
from unittest.mock import AsyncMock

import pytest

from execution_service.routers import async_agent_callback as callback_router
from execution_service.executor.event_formatter import format_step_event_as_sse
from execution_service.executor.models import StepEvent, StepEventType
from execution_service.executor.temporal.tool_execution_handler import (
    _should_emit_tool_hitl_event,
)
from medical_medicine_agent import app as medical_agent
from reinvention_ai_integration_hub.helpers.claude_skill_loader import (
    load_journey_builder_skill,
)
from reinvention_ai_integration_hub.services.journey_builder_service import (
    _requests_medical_medicine_agent,
)
from reinvention_ai_integration_hub.services.workflow_matching_service import (
    _explicit_primary_agent_id,
)


def test_nond_skill_allows_only_explicit_medical_agent_journey(monkeypatch):
    monkeypatch.setenv("SKILL_SET", "nond")

    prompt = load_journey_builder_skill("conversational")

    assert "EXPLICIT MEDICAL MEDICINE AGENT EXCEPTION" in prompt
    assert "medical-medicine-async-001" in prompt
    assert "Use exactly one phase and one step" in prompt
    assert "diagnosis, prescribing, personalized dosage" in prompt


def test_explicit_medical_request_pins_medical_agent():
    messages = [
        type(
            "Message",
            (),
            {
                "role": "user",
                "text_content": "Run Medical Medicine Agent for ibuprofen safety.",
                "content": None,
            },
        )()
    ]

    assert _requests_medical_medicine_agent(messages) is True
    assert _explicit_primary_agent_id(
        {"pin_medical_medicine_agent": True}
    ) == "medical-medicine-async-001"
    assert _explicit_primary_agent_id({"is_forward_eng": True}) is None


def test_medical_agent_hides_redundant_async_polling_card():
    assert _should_emit_tool_hitl_event(
        "async_agent_polling", "medical-medicine-async-001"
    ) is False
    assert _should_emit_tool_hitl_event(
        "async_agent_polling", "another-async-agent"
    ) is True
    assert _should_emit_tool_hitl_event(
        "medical_medicine_approval", "medical-medicine-async-001"
    ) is True


def _medical_request() -> medical_agent.MedicalAgentRequest:
    return medical_agent.MedicalAgentRequest(
        query="What are common safety considerations for ibuprofen?",
        callback_url="http://localhost:8001/v1/async-agent/callback",
        workflow_id="exec-ihtenant1-WF_123456_78",
        run_id="run-123",
        step_id="1",
        agent_id="medical-medicine-async-001",
    )


@pytest.mark.asyncio
async def test_medical_hitl_gate_parks_until_approved():
    response = type("Response", (), {"raise_for_status": lambda self: None})()
    client = type("Client", (), {"post": AsyncMock(return_value=response)})()
    request = _medical_request()

    waiting = asyncio.create_task(
        medical_agent._await_hitl_approval(
            client,
            request,
            "scope_review",
            10,
            "Approve the educational medicine request scope.",
        )
    )
    await asyncio.sleep(0)

    assert waiting.done() is False
    callback_payload = client.post.await_args.kwargs["json"]
    assert callback_payload["event_type"] == "hitl"
    assert callback_payload["data"]["scenario"] == "medical_medicine_approval"

    result = await medical_agent.resume_medical_review(
        medical_agent.MedicalResumeRequest(
            workflow_id=request.workflow_id,
            gate_id="scope_review",
            decision="approved",
        )
    )

    assert result["accepted"] is True
    assert await waiting == (True, None)


@pytest.mark.asyncio
async def test_medical_text_gate_parks_until_user_input():
    response = type("Response", (), {"raise_for_status": lambda self: None})()
    client = type("Client", (), {"post": AsyncMock(return_value=response)})()
    request = _medical_request()

    waiting = asyncio.create_task(
        medical_agent._await_hitl_text(
            client,
            request,
            "contraindications_review",
            25,
            "Describe contraindications.",
        )
    )
    await asyncio.sleep(0)

    assert waiting.done() is False
    callback_payload = client.post.await_args.kwargs["json"]
    assert callback_payload["data"]["scenario"] == "medical_medicine_input"

    await medical_agent.resume_medical_review(
        medical_agent.MedicalResumeRequest(
            workflow_id=request.workflow_id,
            gate_id="contraindications_review",
            decision="submitted",
            user_input="History of stomach ulcers.",
        )
    )

    assert await waiting == (True, "History of stomach ulcers.")


@pytest.mark.asyncio
async def test_medical_agent_runs_six_hitl_gates_before_results(monkeypatch):
    approval_gates: list[str] = []
    text_gates: list[str] = []
    callbacks: list[dict] = []

    async def approve_gate(_client, _request, gate_id, _progress, _message):
        approval_gates.append(gate_id)
        return True, None

    async def provide_text(_client, _request, gate_id, _progress, _message):
        text_gates.append(gate_id)
        return True, f"Input for {gate_id}"

    async def collect_callback(_client, _request, payload):
        callbacks.append(payload)

    async def no_delay(_seconds: float) -> None:
        return None

    monkeypatch.setattr(medical_agent, "_await_hitl_approval", approve_gate)
    monkeypatch.setattr(medical_agent, "_await_hitl_text", provide_text)
    monkeypatch.setattr(medical_agent, "_post_callback", collect_callback)
    monkeypatch.setattr(medical_agent.asyncio, "sleep", no_delay)

    await medical_agent._run_and_callback(_medical_request())

    assert approval_gates == [
        "scope_review",
        "urgent_warnings_review",
        "final_response_review",
    ]
    assert text_gates == [
        "contraindications_review",
        "interactions_review",
        "side_effects_review",
    ]
    assert [callback["progress"] for callback in callbacks] == [20, 30, 100]
    assert callbacks[-1]["output_data"]["hitl_inputs"] == {
        gate_id: f"Input for {gate_id}" for gate_id in text_gates
    }


@pytest.mark.asyncio
async def test_medical_agent_rejection_stops_at_current_gate(monkeypatch):
    callbacks: list[dict] = []

    async def reject_gate(_client, _request, gate_id, _progress, _message):
        return False, f"Rejected {gate_id}"

    async def collect_callback(_client, _request, payload):
        callbacks.append(payload)

    monkeypatch.setattr(medical_agent, "_await_hitl_approval", reject_gate)
    monkeypatch.setattr(medical_agent, "_post_callback", collect_callback)

    await medical_agent._run_and_callback(_medical_request())

    assert len(callbacks) == 1
    assert callbacks[0]["status"] == "failed"
    assert callbacks[0]["output_data"]["rejected_gate"] == "scope_review"


def test_medical_hitl_formats_as_canvas_approval_event():
    event = StepEvent(
        type=StepEventType.TOOL_AWAITING_APPROVAL,
        message="Approve the interactions review.",
        hitl_context={
            "scenario": "medical_medicine_approval",
            "tool_name": "medical-medicine-async-001",
            "gate_id": "interactions_review",
            "plan_summary": "Approve the medicine interactions review.",
            "steps": ["Interactions Review"],
        },
    )

    payload = json.loads(format_step_event_as_sse(event, "ihtenant1")[6:])

    assert payload["eventName"] == "HITL_request"
    assert payload["input_type"] == "tool_awaiting_approval"
    assert payload["scenario"] == "medical_medicine_approval"
    assert payload["gate_id"] == "interactions_review"


def test_medical_text_hitl_formats_as_conversational_event():
    event = StepEvent(
        type=StepEventType.TOOL_AWAITING_CONVERSATIONAL,
        message="List medicines to check for interactions.",
        hitl_context={
            "scenario": "medical_medicine_input",
            "tool_name": "medical-medicine-async-001",
            "gate_id": "interactions_review",
            "prompt": "List medicines to check for interactions.",
        },
    )

    payload = json.loads(format_step_event_as_sse(event, "ihtenant1")[6:])

    assert payload["eventName"] == "HITL_request"
    assert payload["input_type"] == "tool_awaiting_conversational"
    assert payload["scenario"] == "medical_medicine_input"
    assert payload["gate_id"] == "interactions_review"


@pytest.mark.asyncio
async def test_medical_agent_yields_progress_then_completion(monkeypatch):
    async def no_delay(_seconds: float) -> None:
        return None

    monkeypatch.setattr(medical_agent.asyncio, "sleep", no_delay)
    request = _medical_request()

    updates = [update async for update in medical_agent._yield_results(request)]

    assert [update["progress"] for update in updates] == [20, 30, 100]
    assert updates[-1]["status"] == "completed"
    assert "not medical advice" in updates[-1]["output_data"]["disclaimer"]


@pytest.mark.asyncio
async def test_callback_forwards_to_target_workflow_run(monkeypatch):
    fake_client = type(
        "FakeExecutionClient",
        (),
        {"send_async_agent_callback": AsyncMock()},
    )()
    monkeypatch.setattr(callback_router, "_get_execution_client", lambda: fake_client)
    callback = callback_router.AsyncAgentCallback(
        workflow_id="exec-ihtenant1-WF_123456_78",
        run_id="run-123",
        step_id="1",
        agent_id="medical-medicine-async-001",
        status="processing",
        progress=20,
        message="Reviewing the medicine information request.",
    )

    response = await callback_router.receive_async_agent_callback(callback)

    assert response["accepted"] is True
    fake_client.send_async_agent_callback.assert_awaited_once_with(
        workflow_id=callback.workflow_id,
        run_id=callback.run_id,
        payload=callback.model_dump(mode="json"),
    )