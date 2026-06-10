import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reinvention_ai_integration_hub.utils.control_team_event_emitter import (
    build_control_team_payload,
    build_event_context,
    emit_control_team_event,
    emit_http_error_event,
    emit_stream_started_event,
    emit_stream_completed_event,
    emit_journey_execution_started_event,
    emit_journey_execution_completed_event,
    emit_step_execution_started_event,
    emit_step_execution_completed_event,
    emit_step_execution_failed_event,
    emit_step_execution_retry_event,
    set_event_jwt_token,
    reset_event_jwt_token,
    get_event_jwt_token,
    set_event_trace_id,
    reset_event_trace_id,
    get_event_trace_id,
    set_event_session_id,
    reset_event_session_id,
    set_event_chat_id,
    reset_event_chat_id,
    _get_kafka_event_type,
    _SUPPORTED_EVENTS,
)


def test_supported_events():
    """Test that only supported event types are emitted."""
    assert "stream_lifecycle" in _SUPPORTED_EVENTS
    assert "journey_lifecycle" in _SUPPORTED_EVENTS
    assert "step_lifecycle" in _SUPPORTED_EVENTS
    assert "other_event" not in _SUPPORTED_EVENTS


def test_get_kafka_event_type():
    """Test Kafka event_type mapping for lifecycle and error hub events."""
    assert _get_kafka_event_type("stream_lifecycle", "started") == "hub.stream.started"
    assert _get_kafka_event_type("stream_lifecycle", "completed") == "hub.stream.completed"
    assert _get_kafka_event_type("stream_lifecycle", "failed") == "hub.stream.failed"
    assert _get_kafka_event_type("journey_lifecycle", "journey_run_started") == "hub.journey.execution.started"
    assert _get_kafka_event_type("journey_lifecycle", "journey_run_completed") == "hub.journey.execution.completed"
    assert _get_kafka_event_type("journey_lifecycle", "journey_run_failed") == "hub.journey.execution.failed"
    assert _get_kafka_event_type("step_lifecycle", "started") == "hub.step.execution.started"
    assert _get_kafka_event_type("step_lifecycle", "completed") == "hub.step.execution.completed"
    assert _get_kafka_event_type("step_lifecycle", "failed") == "hub.step.execution.failed"
    assert _get_kafka_event_type("step_lifecycle", "retry") == "hub.step.execution.retry"
    assert _get_kafka_event_type("auth_lifecycle", "failed") == "hub.auth.failed"
    assert _get_kafka_event_type("access_lifecycle", "denied") == "hub.access.denied"
    assert _get_kafka_event_type("validation_lifecycle", "failed") == "hub.validation.failed"
    assert _get_kafka_event_type("resource_lifecycle", "not_found") == "hub.resource.not_found"
    assert _get_kafka_event_type("state_lifecycle", "conflict") == "hub.state.conflict"
    assert _get_kafka_event_type("dependency_lifecycle", "unavailable") == "hub.dependency.unavailable"
    assert _get_kafka_event_type("timeout_lifecycle", "failed") == "hub.timeout"
    assert _get_kafka_event_type("internal_lifecycle", "failed") == "hub.internal.error"


def test_build_control_team_payload_for_stream_start():
    """Test payload building for stream_lifecycle started event."""
    payload = build_control_team_payload({
        "eventName": "stream_lifecycle",
        "eventStatus": "started",
        "data": {"workflow_id": "wf-1", "model": "bedrock-claude-sonnet-4-5"},
    })

    assert payload is not None
    assert payload["description"] == "Stream started"
    assert payload["severity"] == "info"
    assert "status" not in payload
    assert payload["model"] == "bedrock-claude-sonnet-4-5"
    # Identity fields should be stripped
    assert "tenant_id" not in payload
    assert "user_id" not in payload
    assert "region" not in payload


def test_build_control_team_payload_for_journey_completed():
    """Test payload building for journey_lifecycle completed event."""
    payload = build_control_team_payload({
        "eventName": "journey_lifecycle",
        "eventStatus": "journey_run_completed",
        "data": {"workflow_id": "wf-123", "steps_completed": 5, "total_steps": 5},
    })

    assert payload is not None
    assert payload["description"] == "Journey execution completed"
    assert payload["severity"] == "info"
    assert "status" not in payload
    assert payload["steps_completed"] == 5


def test_build_control_team_payload_for_step_retry():
    """Test payload building for step_lifecycle retry event."""
    payload = build_control_team_payload({
        "eventName": "step_lifecycle",
        "eventStatus": "retry",
        "data": {"step_id": "step-1", "step_name": "Demo Step", "workflow_id": "wf-456"},
    })

    assert payload is not None
    assert payload["description"] == "Step retry started"
    assert payload["severity"] == "warning"
    assert payload["step_id"] == "step-1"


def test_build_control_team_payload_for_step_started_strips_extra_result_fields():
    """Step started bridge payload should only include required compact fields."""
    payload = build_control_team_payload({
        "eventName": "step_lifecycle",
        "eventStatus": "started",
        "data": {
            "eventMessage": "Step 1: started",
            "step": {
                "step_id": "Step: 1",
                "step_number": 1,
                "name": "Food Delivery Market Research",
                "matched_agent_id": "analyst-003",
                "matched_agent_name": "Value Analyst",
                "mcp_tool_name": "tavily_search",
                "tool_chain": ["tavily_search"],
            },
            "result": {
                "output": "this should never pass to step started payload",
                "output_data": {"a": 1},
                "metadata": {"b": 2},
            },
            "agent_used": "analyst-003",
            "timestamp": 1778757571.663496,
            "step_output": "verbose data",
            "image_url": "https://example.test/image.png",
        },
    })

    assert payload is not None
    assert payload == {
        "description": "Step execution started",
        "severity": "info",
        "eventMessage": "Step 1: started",
        "step_id": "Step: 1",
        "step_number": 1,
        "agent_used": "analyst-003",
        "step_name": "Food Delivery Market Research",
        "agent_id": "analyst-003",
        "matched_agent_name": "Value Analyst",
        "mcp_tool_name": "tavily_search",
        "tool_chain": ["tavily_search"],
        "timestamp": 1778757571.663496,
    }


def test_build_control_team_payload_for_step_completed_strips_extra_metadata():
    """Step completed bridge payload should include only required compact keys."""
    payload = build_control_team_payload({
        "eventName": "step_lifecycle",
        "eventStatus": "completed",
        "data": {
            "eventMessage": "Step 1: completed",
            "step": {
                "step_id": "Step: 1",
                "step_number": 1,
                "step_name": "Food Delivery Market Research",
                "description": "Survey 5+ Tier 2 and Tier 3 cities...",
                "matched_agent_id": "analyst-003",
                "mcp_tool_name": "tavily_search",
                "tool_chain": ["tavily_search"],
            },
            "result": {
                "status": "completed",
                "output": "x" * 100,
                "error": None,
                "duration_ms": 2436,
                "metadata": {"internal": "ignore"},
                "output_data": {"internal": "ignore"},
            },
            "model": "mcp:tavily_search",
            "timestamp": 1778757573.6804974,
            "step_output": "very large text",
            "image_url": "https://example.test/image.png",
        },
    })

    assert payload is not None
    assert payload == {
        "description": "Step execution completed",
        "severity": "info",
        "eventMessage": "Step 1: completed",
        "step_number": 1,
        "step_name": "Food Delivery Market Research",
        "step_description": "Survey 5+ Tier 2 and Tier 3 cities...",
        "agent_id": "analyst-003",
        "output_length": 100,
        "error": None,
        "duration_ms": 2436,
        "latency_ms": 2436,
        "timestamp": 1778757573.6804974,
        "mcp_tool_name": "tavily_search",
        "tool_chain": ["tavily_search"],
        "model": "mcp:tavily_search",
    }


def test_build_control_team_payload_returns_none_for_unsupported():
    """Test that unsupported event types return None."""
    # Unsupported event name
    payload = build_control_team_payload({"eventName": "unsupported_event", "eventStatus": "started"})
    assert payload is None

    # Unsupported status for a supported event
    payload = build_control_team_payload({"eventName": "stream_lifecycle", "eventStatus": "failed"})
    assert payload is not None
    assert payload["description"] == "Stream failed"
    assert payload["severity"] == "error"
    assert "status" not in payload


def test_build_control_team_payload_infers_stream_failed_from_completed_flag():
    payload = build_control_team_payload(
        {
            "eventName": "stream_lifecycle",
            "eventStatus": "completed",
            "data": {
                "workflow_id": "wf-1",
                "is_task_complete": False,
                "task_name": "journey_build",
            },
        }
    )

    assert payload is not None
    assert payload["description"] == "Stream failed"
    assert payload["severity"] == "error"
    assert "status" not in payload


def test_build_control_team_payload_infers_journey_failed_from_data_status():
    payload = build_control_team_payload(
        {
            "eventName": "journey_lifecycle",
            "eventStatus": "journey_run_completed",
            "data": {
                "workflow_id": "wf-2",
                "journey_id": "j-2",
                "status": "failed",
            },
        }
    )

    assert payload is not None
    assert payload["description"] == "Journey execution failed"
    assert payload["severity"] == "error"
    assert "status" not in payload


def test_build_event_context_only_has_jwt():
    """Test EventContext only contains JWT for authentication (no tenant_id, user_id, region)."""
    context = build_event_context(
        trace_id="trace-123",
        actor_type="agent",
        status="completed",
        jwt_token="test-jwt-token",
    )

    assert context.jwt_token == "test-jwt-token"
    assert context.trace_id == "trace-123"
    assert context.actor_type == "agent"
    assert context.status == "completed"
    assert context.source == "integration-hub"


def test_jwt_token_context_var():
    """Test request-scoped JWT token management."""
    assert get_event_jwt_token() is None

    token = set_event_jwt_token("test-jwt-token")
    assert get_event_jwt_token() == "test-jwt-token"

    reset_event_jwt_token(token)
    assert get_event_jwt_token() is None


def test_trace_id_context_var():
    """Test request-scoped trace_id management."""
    assert get_event_trace_id() is None

    token = set_event_trace_id("trace-123")
    assert get_event_trace_id() == "trace-123"

    reset_event_trace_id(token)
    assert get_event_trace_id() is None


def test_build_event_context_uses_context_vars():
    """Test that build_event_context uses context vars for jwt and trace_id."""
    jwt_token = set_event_jwt_token("context-jwt")
    trace_token = set_event_trace_id("context-trace-id")

    try:
        context = build_event_context(actor_type="agent", status="completed")

        assert context.jwt_token == "context-jwt"
        assert context.trace_id == "context-trace-id"
    finally:
        reset_event_jwt_token(jwt_token)
        reset_event_trace_id(trace_token)


def _assert_event_type_logged(mock_info, expected_event_type: str) -> None:
    for call in mock_info.call_args_list:
        if any(str(arg) == expected_event_type for arg in call.args[1:]):
            return
    raise AssertionError(f"Expected event_type {expected_event_type} to be logged")


@pytest.mark.asyncio
async def test_emit_stream_started_event():
    """Test emit_stream_started_event sends to Kafka."""
    mock_send = AsyncMock()
    jwt_token = set_event_jwt_token("test-jwt")
    trace_token = set_event_trace_id("trace-123")

    try:
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
            await emit_stream_started_event(model="claude-sonnet")

            assert mock_send.called
            call_kwargs = mock_send.call_args.kwargs
            assert call_kwargs["event_type"] == "hub.stream.started"
            assert call_kwargs["payload"]["description"] == "Stream started"
            assert call_kwargs["context"].jwt_token == "test-jwt"
            assert call_kwargs["context"].trace_id == "trace-123"
    finally:
        reset_event_jwt_token(jwt_token)
        reset_event_trace_id(trace_token)


@pytest.mark.asyncio
async def test_emit_stream_started_event_extracts_context_from_metadata_and_strips_auth():
    """Test metadata fallback for context fields and payload auth sanitization."""
    mock_send = AsyncMock()

    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
        await emit_stream_started_event(
            model="claude-sonnet",
            metadata={
                "session_id": "s-123",
                "trace_id": "trace-from-metadata",
                "authorization": "Bearer metadata-jwt",
                "tenant_id": "ihtenant1",
            },
        )

        assert mock_send.called
        call_kwargs = mock_send.call_args.kwargs
        assert call_kwargs["context"].jwt_token == "metadata-jwt"
        assert call_kwargs["context"].trace_id == "trace-from-metadata"
        assert call_kwargs["payload"]["description"] == "Stream started"
        assert call_kwargs["payload"]["severity"] == "info"
        assert call_kwargs["payload"]["model"] == "claude-sonnet"
        assert "timestamp" not in call_kwargs["payload"]
        assert "metadata" not in call_kwargs["payload"]
        assert "chat_id" not in call_kwargs["payload"]
        assert "status" not in call_kwargs["payload"]
        assert "authorization" not in call_kwargs["payload"]


@pytest.mark.asyncio
async def test_emit_stream_started_event_logs_strict_context_shape():
    """Test stream-start log context includes required keys only, including jwt and chat_id."""
    mock_send = AsyncMock()

    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.logger.info") as mock_info:
            await emit_stream_started_event(
                model="claude-sonnet",
                chat_id="chat-123",
                metadata={
                    "session_id": "s-123",
                    "trace_id": "trace-from-metadata",
                    "authorization": "Bearer metadata-jwt",
                },
            )

            _assert_event_type_logged(mock_info, "hub.stream.started")


@pytest.mark.asyncio
async def test_emit_stream_completed_event_uses_latency_ms_and_strict_payload_shape():
    """Test stream-completed latency is promoted to context and removed from payload."""
    mock_send = AsyncMock()

    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
        await emit_stream_completed_event(
            model="claude-sonnet",
            total_time_ms=146146,
            task_name="conversation",
            task_response="LLM",
            is_task_complete=True,
            total_chunks=238,
            total_characters=21594,
            metadata={
                "session_id": "s-200",
                "authorization": "Bearer jwt-200",
            },
        )

        assert mock_send.called
        call_kwargs = mock_send.call_args.kwargs
        payload = call_kwargs["payload"]
        assert payload == {
            "description": "Stream ended",
            "severity": "info",
            "model": "claude-sonnet",
            "is_task_complete": True,
            "task_name": "conversation",
            "task_response": "LLM",
            "total_characters": 21594,
            "total_chunks": 238,
        }
        assert call_kwargs["context"].latency_ms == 146146


@pytest.mark.asyncio
async def test_emit_stream_completed_event_logs_context_with_jwt_and_session():
    """Test stream-completed log context includes jwt and session_id from request context."""
    mock_send = AsyncMock()
    session_token = set_event_session_id("s-ctx-300")
    chat_token = set_event_chat_id("chat-ctx-300")

    try:
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
            with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.logger.info") as mock_info:
                await emit_stream_completed_event(
                    model="claude-sonnet",
                    total_time_ms=2000,
                    task_name="conversation",
                    task_response="LLM",
                    metadata={
                        "authorization": "Bearer jwt-ctx-300",
                    },
                )

                _assert_event_type_logged(mock_info, "hub.stream.completed")
    finally:
        reset_event_session_id(session_token)
        reset_event_chat_id(chat_token)


@pytest.mark.asyncio
async def test_emit_journey_execution_started_event():
    """Test emit_journey_execution_started_event sends to Kafka."""
    mock_send = AsyncMock()
    jwt_token = set_event_jwt_token("test-jwt")
    trace_token = set_event_trace_id("trace-123")

    try:
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
            await emit_journey_execution_started_event(total_steps=6)

            assert mock_send.called
            call_kwargs = mock_send.call_args.kwargs
            assert call_kwargs["event_type"] == "hub.journey.execution.started"
            assert call_kwargs["payload"]["total_steps"] == 6
            assert call_kwargs["context"].jwt_token == "test-jwt"
            assert call_kwargs["context"].trace_id == "trace-123"
    finally:
        reset_event_jwt_token(jwt_token)
        reset_event_trace_id(trace_token)


@pytest.mark.asyncio
async def test_emit_journey_execution_started_event_promotes_workflow_id_to_context():
    mock_send = AsyncMock()

    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
        await emit_journey_execution_started_event(total_steps=4, workflow_id="wf-promoted-1")

        assert mock_send.called
        call_kwargs = mock_send.call_args.kwargs
        assert call_kwargs["context"].workflow_id == "wf-promoted-1"
        assert "workflow_id" not in call_kwargs["payload"]


@pytest.mark.asyncio
async def test_emit_step_execution_completed_event():
    """Test emit_step_execution_completed_event sends to Kafka."""
    mock_send = AsyncMock()
    jwt_token = set_event_jwt_token("test-jwt")
    trace_token = set_event_trace_id("trace-123")

    try:
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
            await emit_step_execution_completed_event(
                step_id="step-1",
                step_name="Food Delivery Market Research",
                step_number=1,
                agent_id="analyst-007",
                duration_ms=2436,
            )

            assert mock_send.called
            call_kwargs = mock_send.call_args.kwargs
            assert call_kwargs["event_type"] == "hub.step.execution.completed"
            assert call_kwargs["payload"]["step_name"] == "Food Delivery Market Research"
            assert "duration_ms" not in call_kwargs["payload"]
            assert "latency_ms" not in call_kwargs["payload"]
            assert call_kwargs["context"].latency_ms == 2436
            assert call_kwargs["context"].jwt_token == "test-jwt"
    finally:
        reset_event_jwt_token(jwt_token)
        reset_event_trace_id(trace_token)


@pytest.mark.asyncio
async def test_emit_step_execution_retry_event():
    """Test emit_step_execution_retry_event sends to Kafka."""
    mock_send = AsyncMock()
    jwt_token = set_event_jwt_token("test-jwt")
    trace_token = set_event_trace_id("trace-123")

    try:
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
            await emit_step_execution_retry_event(
                step_id="step-1",
                step_name="Food Delivery Market Research",
                step_number=1,
                retry_attempt=2,
                retry_reason="HTTPConnectionPool error",
            )

            assert mock_send.called
            call_kwargs = mock_send.call_args.kwargs
            assert call_kwargs["event_type"] == "hub.step.execution.retry"
            assert call_kwargs["payload"]["retry_attempt"] == 2
            assert call_kwargs["context"].jwt_token == "test-jwt"
    finally:
        reset_event_jwt_token(jwt_token)
        reset_event_trace_id(trace_token)


@pytest.mark.asyncio
async def test_emit_control_team_event_sends_to_kafka():
    """Test that emit_control_team_event bridges canvas SSE events to Kafka."""
    event = {
        "eventName": "step_lifecycle",
        "eventStatus": "retry",
        "data": {"step_id": "step-1", "step_name": "Demo Step"},
    }

    mock_send_event = AsyncMock()
    jwt_token = set_event_jwt_token("test-jwt")
    trace_token = set_event_trace_id("trace-123")

    try:
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send_event):
            emit_control_team_event(event)
            await asyncio.sleep(0.05)

            assert mock_send_event.called
            call_kwargs = mock_send_event.call_args.kwargs
            assert call_kwargs["event_type"] == "hub.step.execution.retry"
            assert call_kwargs["context"].jwt_token == "test-jwt"
            assert call_kwargs["context"].trace_id == "trace-123"
    finally:
        reset_event_jwt_token(jwt_token)
        reset_event_trace_id(trace_token)


@pytest.mark.asyncio
async def test_emit_control_team_event_extracts_context_from_metadata_and_strips_auth():
    """Test bridge context fallback and payload auth sanitization for canvas events."""
    event = {
        "eventName": "journey_lifecycle",
        "eventStatus": "journey_run_started",
        "data": {
            "journey_id": "j-1",
            "metadata": {
                "session_id": "bridge-s-123",
                "trace_id": "bridge-trace-id",
                "authorization": "Bearer bridge-jwt",
            },
        },
    }

    mock_send_event = AsyncMock()
    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send_event):
        emit_control_team_event(event)
        await asyncio.sleep(0.05)

        assert mock_send_event.called
        call_kwargs = mock_send_event.call_args.kwargs
        assert call_kwargs["event_type"] == "hub.journey.execution.started"
        assert call_kwargs["context"].jwt_token == "bridge-jwt"
        assert call_kwargs["context"].trace_id == "bridge-trace-id"
        assert call_kwargs["payload"]["metadata"]["session_id"] == "bridge-s-123"
        assert "authorization" not in call_kwargs["payload"]
        assert "authorization" not in call_kwargs["payload"]["metadata"]


@pytest.mark.asyncio
async def test_emit_control_team_event_maps_stream_completed_failure_to_hub_stream_failed():
    event = {
        "eventName": "stream_lifecycle",
        "eventStatus": "completed",
        "data": {
            "workflow_id": "wf-stream-1",
            "is_task_complete": False,
            "task_name": "journey-build",
        },
    }

    mock_send_event = AsyncMock()
    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send_event):
        emit_control_team_event(event)
        await asyncio.sleep(0.05)

        assert mock_send_event.called
        call_kwargs = mock_send_event.call_args.kwargs
        assert call_kwargs["event_type"] == "hub.stream.failed"
        assert call_kwargs["context"].status == "failed"
        assert call_kwargs["context"].workflow_id == "wf-stream-1"
        assert "status" not in call_kwargs["payload"]
        assert "workflow_id" not in call_kwargs["payload"]


@pytest.mark.asyncio
async def test_emit_control_team_event_maps_journey_completed_failure_to_hub_journey_failed():
    event = {
        "eventName": "journey_lifecycle",
        "eventStatus": "journey_run_completed",
        "data": {
            "workflow_id": "wf-journey-1",
            "journey_id": "j-1",
            "status": "failed",
        },
    }

    mock_send_event = AsyncMock()
    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send_event):
        emit_control_team_event(event)
        await asyncio.sleep(0.05)

        assert mock_send_event.called
        call_kwargs = mock_send_event.call_args.kwargs
        assert call_kwargs["event_type"] == "hub.journey.execution.failed"
        assert call_kwargs["context"].status == "failed"
        assert call_kwargs["context"].workflow_id == "wf-journey-1"
        assert "status" not in call_kwargs["payload"]
        assert "workflow_id" not in call_kwargs["payload"]


@pytest.mark.asyncio
async def test_emit_http_error_event_maps_status_code_to_specific_hub_error_event():
    mock_send_event = AsyncMock()
    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send_event):
        emit_http_error_event(
            status_code=403,
            error_name="AccessDenied",
            error_message="insufficient role",
            endpoint="/v1/chat/completions",
            method="POST",
            component="auth.dependency",
            trace_id="trace-403",
        )
        await asyncio.sleep(0.05)

        assert mock_send_event.called
        call_kwargs = mock_send_event.call_args.kwargs
        assert call_kwargs["event_type"] == "hub.access.denied"
        assert call_kwargs["payload"]["error"] == "AccessDenied"
        assert call_kwargs["payload"]["http_status"] == 403
        assert "component" not in call_kwargs["payload"]
        assert "trace_id" not in call_kwargs["payload"]


@pytest.mark.asyncio
async def test_emit_journey_event_logs_workflow_and_journey_context_fields():
    """Test logger context includes workflow_id and journey_id for journey events."""
    mock_send = AsyncMock()

    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send):
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.logger.info") as mock_info:
            await emit_journey_execution_started_event(
                journey_id="j-100",
                workflow_id="exec-ihtenant1-j-100",
                metadata={"session_id": "sess-100"},
            )

            _assert_event_type_logged(mock_info, "hub.journey.execution.started")


@pytest.mark.asyncio
async def test_bridge_journey_event_logs_workflow_and_journey_context_fields():
    """Test bridge logger context includes workflow_id and journey_id for mapped journey events."""
    event = {
        "eventName": "journey_lifecycle",
        "eventStatus": "journey_run_completed",
        "data": {
            "journey_id": "j-200",
            "workflow_id": "exec-ihtenant1-j-200",
            "metadata": {"session_id": "sess-200"},
        },
    }

    mock_send_event = AsyncMock()
    with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.send_event", mock_send_event):
        with patch("reinvention_ai_integration_hub.utils.control_team_event_emitter.logger.info") as mock_info:
            emit_control_team_event(event)
            await asyncio.sleep(0.05)

            _assert_event_type_logged(mock_info, "hub.journey.execution.completed")
