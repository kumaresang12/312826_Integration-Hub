"""
Unit tests for a2a_step_executor.py — SDK 1.0.x (protobuf-based) API.

These tests use the REAL installed a2a-sdk (1.0.x) types and monkeypatch
only the network layer (RemoteAgentConnection.send_message) so no actual
HTTP calls are made.
"""
import pytest

from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    Artifact,
    Message,
    Part,
    Role,
    StreamResponse,
    Task,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)

from reinvention_ai_integration_hub.executor.a2a_step_executor import (
    call_a2a_agent,
    RemoteAgentConnection,
    _RemoteAgentSession,
    _build_agent_card,
    _ACTIVE_STATES,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_card(base_url: str = "http://test-agent:9042") -> AgentCard:
    """Build a minimal valid AgentCard for JSONRPC (1.0.x SDK)."""
    return AgentCard(
        name="Test Agent",
        description="Unit test agent",
        version="1.0.0",
        supported_interfaces=[AgentInterface(protocol_binding="JSONRPC", url=base_url + "/")],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(),
        skills=[],
    )


def _make_message_event(text: str) -> StreamResponse:
    """Build a StreamResponse wrapping a Message payload."""
    sr = StreamResponse()
    sr.message.message_id = "test-msg-id"
    sr.message.role = Role.Value('ROLE_AGENT')
    part = sr.message.parts.add()
    part.text = text
    return sr


def _make_status_event(text: str, state_name: str = 'TASK_STATE_WORKING') -> StreamResponse:
    """Build a StreamResponse wrapping a TaskStatusUpdateEvent payload."""
    sr = StreamResponse()
    sr.status_update.task_id = "task-1"
    sr.status_update.context_id = "ctx-1"
    sr.status_update.status.state = TaskState.Value(state_name)
    part = sr.status_update.status.message.parts.add()
    part.text = text
    return sr


def _make_artifact_event(text: str) -> StreamResponse:
    """Build a StreamResponse wrapping a TaskArtifactUpdateEvent payload."""
    sr = StreamResponse()
    sr.artifact_update.task_id = "task-2"
    sr.artifact_update.context_id = "ctx-2"
    part = sr.artifact_update.artifact.parts.add()
    part.text = text
    return sr


def _make_task_event(text: str, state_name: str = 'TASK_STATE_COMPLETED') -> StreamResponse:
    """Build a StreamResponse wrapping a Task payload."""
    sr = StreamResponse()
    sr.task.id = "task-3"
    sr.task.status.state = TaskState.Value(state_name)
    part = sr.task.status.message.parts.add()
    part.text = text
    return sr


# ── Tests ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_call_a2a_agent_sends_message_and_returns_text(monkeypatch):
    """
    call_a2a_agent builds a card from base_url and returns the text from
    RemoteAgentConnection.send_message — no card discovery round-trip.
    """
    base_url = "http://example-agent:9000"

    async def fake_send_message(self_conn, text):
        return "Agent response"

    monkeypatch.setattr(
        "reinvention_ai_integration_hub.executor.a2a_step_executor"
        ".RemoteAgentConnection.send_message",
        fake_send_message,
    )

    result = await call_a2a_agent(base_url, "Do the task", timeout=5)
    assert result == "Agent response"


@pytest.mark.asyncio
async def test_call_a2a_agent_strips_trailing_slash(monkeypatch):
    """
    call_a2a_agent must strip trailing slash from base_url before building card.
    The card URL should be base_url + "/" (with exactly one slash).
    """
    base_url = "http://agent-host:8080"
    captured = []

    async def fake_send_message(self_conn, text):
        captured.append(self_conn.agent_card)
        return "ok"

    monkeypatch.setattr(
        "reinvention_ai_integration_hub.executor.a2a_step_executor"
        ".RemoteAgentConnection.send_message",
        fake_send_message,
    )

    await call_a2a_agent(base_url + "/", "test", timeout=5)
    assert len(captured) == 1
    # The card interface URL must end with exactly one slash
    card = captured[0]
    interface_url = card.supported_interfaces[0].url
    assert interface_url == base_url + "/"


def test_build_agent_card_uses_jsonrpc():
    """_build_agent_card must produce a JSONRPC interface card."""
    card = _build_agent_card("http://myagent:7000")
    assert len(card.supported_interfaces) == 1
    iface = card.supported_interfaces[0]
    assert iface.protocol_binding == "JSONRPC"
    assert iface.url == "http://myagent:7000/"


def test_record_and_extract_message_event():
    """
    _record_and_extract should extract text from a Message StreamResponse and
    accumulate it in session.message_text.
    """
    card = _make_card()
    conn = RemoteAgentConnection(card)

    event = _make_message_event("Hello from agent")
    result = conn._record_and_extract(event)
    assert result == "Hello from agent"
    assert conn.session.message_text == ["Hello from agent"]


def test_record_and_extract_artifact_event():
    """
    _record_and_extract should extract text from an artifact_update event and
    accumulate it in session.artifact_text.
    """
    card = _make_card()
    conn = RemoteAgentConnection(card)

    event = _make_artifact_event("Artifact output text")
    result = conn._record_and_extract(event)
    assert result == "Artifact output text"
    assert conn.session.artifact_text == ["Artifact output text"]
    assert conn.session.task_id == "task-2"
    assert conn.session.context_id == "ctx-2"


def test_record_and_extract_status_event():
    """
    _record_and_extract should extract text from a status_update event and
    accumulate it in session.status_text.
    """
    card = _make_card()
    conn = RemoteAgentConnection(card)

    event = _make_status_event("Status message text", 'TASK_STATE_WORKING')
    result = conn._record_and_extract(event)
    assert result == "Status message text"
    assert conn.session.status_text == ["Status message text"]
    assert conn.session.task_state == TaskState.Value('TASK_STATE_WORKING')


def test_record_and_extract_task_event():
    """
    _record_and_extract should extract text from a task event (status message).
    """
    card = _make_card()
    conn = RemoteAgentConnection(card)

    event = _make_task_event("Task status text", 'TASK_STATE_COMPLETED')
    result = conn._record_and_extract(event)
    assert result == "Task status text"
    assert conn.session.status_text == ["Task status text"]
    assert conn.session.task_id == "task-3"


def test_best_response_text_priority():
    """
    _best_response_text should prefer artifact → status → message text.
    """
    card = _make_card()
    conn = RemoteAgentConnection(card)

    conn.session.message_text = ["msg"]
    conn.session.status_text = ["status"]
    conn.session.artifact_text = ["artifact"]
    assert conn._best_response_text() == "artifact"

    conn.session.artifact_text = []
    assert conn._best_response_text() == "status"

    conn.session.status_text = []
    assert conn._best_response_text() == "msg"

    conn.session.message_text = []
    assert conn._best_response_text() == "Remote agent completed without returning text."


def test_session_should_continue_task():
    """TaskState protobuf values should drive should_continue_task correctly."""
    session = _RemoteAgentSession()

    session.task_state = TaskState.Value('TASK_STATE_WORKING')
    assert session.should_continue_task() is True

    session.task_state = TaskState.Value('TASK_STATE_SUBMITTED')
    assert session.should_continue_task() is True

    session.task_state = TaskState.Value('TASK_STATE_INPUT_REQUIRED')
    assert session.should_continue_task() is True

    session.task_state = TaskState.Value('TASK_STATE_COMPLETED')
    assert session.should_continue_task() is False

    session.task_state = TaskState.Value('TASK_STATE_FAILED')
    assert session.should_continue_task() is False


def test_text_from_parts_extracts_text():
    """_text_from_parts should extract text from protobuf Part instances."""
    card = _make_card()
    conn = RemoteAgentConnection(card)

    p1 = Part()
    p1.text = "Hello"
    p2 = Part()
    p2.text = "World"
    result = conn._text_from_parts([p1, p2])
    assert result == "Hello\nWorld"


def test_text_from_parts_empty():
    card = _make_card()
    conn = RemoteAgentConnection(card)
    assert conn._text_from_parts([]) is None
    assert conn._text_from_parts(None) is None
