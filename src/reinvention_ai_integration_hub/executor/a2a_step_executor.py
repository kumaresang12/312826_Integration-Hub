"""
A2A Step Executor
=================

Calls an A2A-compliant agent (generated and deployed via the ASL agent generator)
using the official ``a2a-sdk`` (1.0.x, protobuf-based API).

Entry point:
    output_text = await call_a2a_agent(base_url, message_text, timeout=300)

The agent URL comes from agent.runtime["http_config"]["base_url"], populated
after ASL deploy.  We build a minimal card from that URL (JSONRPC at POST /)
and send the message via SendMessageRequest — no card discovery needed.

SDK API notes (1.0.x — protobuf):
- Part is a protobuf Message; set text via part.text = "..."
- Message.parts is a repeated field; add via msg.parts.add().text = "..."
- Role: Role.Value('ROLE_USER') / Role.Value('ROLE_AGENT')
- TaskState: TaskState.Value('TASK_STATE_COMPLETED') etc.
- send_message takes SendMessageRequest, yields AsyncIterator[StreamResponse]
- StreamResponse has oneof payload: .task, .message, .status_update, .artifact_update
- AgentCard uses supported_interfaces=[AgentInterface(protocol_binding="JSONRPC", url=...)]
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from uuid import uuid4

import httpx
from a2a.client import ClientConfig, ClientFactory
from a2a.client.errors import A2AClientError
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    Message,
    Part,
    Role,
    SendMessageRequest,
    StreamResponse,
    Task,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatusUpdateEvent,
)

logger = logging.getLogger(__name__)

# Protobuf enum values (cached for readability)
_ROLE_USER = Role.Value('ROLE_USER')

# States where the task is still in progress
_ACTIVE_STATES = {
    TaskState.Value('TASK_STATE_SUBMITTED'),
    TaskState.Value('TASK_STATE_WORKING'),
    TaskState.Value('TASK_STATE_INPUT_REQUIRED'),
    TaskState.Value('TASK_STATE_AUTH_REQUIRED'),
}


# ── Session state ─────────────────────────────────────────────────────────────

@dataclass
class _RemoteAgentSession:
    context_id: str | None = None
    task_id: str | None = None
    task_state: int | None = None
    artifact_text: list[str] = field(default_factory=list)
    status_text: list[str] = field(default_factory=list)
    message_text: list[str] = field(default_factory=list)

    def should_continue_task(self) -> bool:
        return self.task_state in _ACTIVE_STATES


# ── Remote agent connection ───────────────────────────────────────────────────

class RemoteAgentConnection:
    """
    Wraps the a2a-sdk 1.0.x client to send a message to a remote A2A agent and
    stream back the aggregated text response.

    SDK 1.0.x streaming model:
      client.send_message(SendMessageRequest) -> AsyncIterator[StreamResponse]
      StreamResponse.payload oneof: task | message | status_update | artifact_update
    """

    def __init__(self, agent_card: AgentCard, base_url: str | None = None):
        self.agent_card = agent_card
        self.base_url = base_url
        self.session = _RemoteAgentSession()

    async def send_message(self, text: str) -> str:
        """Send a message and return the aggregated response text."""
        async for _ in self.stream_message(text):
            pass
        return self._best_response_text()

    async def stream_message(self, text: str) -> AsyncIterator[str]:
        """Yield streamed text chunks as they arrive from the agent."""
        last_stream_text = None
        self.session.artifact_text.clear()
        self.session.status_text.clear()
        self.session.message_text.clear()

        request = self._build_request(text)
        http_client = httpx.AsyncClient(timeout=300)
        config = ClientConfig(
            streaming=True,
            httpx_client=http_client,
            accepted_output_modes=self._accepted_output_modes(),
        )
        client = ClientFactory(config).create(self.agent_card)

        try:
            async with http_client:
                async for event in client.send_message(request):
                    chunk = self._record_and_extract(event)
                    if chunk and chunk != last_stream_text:
                        last_stream_text = chunk
                        yield chunk
        except A2AClientError as e:
            raise RuntimeError(f"A2A client error from remote agent: {e}") from e

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _accepted_output_modes(self) -> list[str]:
        modes = list(self.agent_card.default_output_modes or [])
        return modes or ["text", "text/plain"]

    def _build_request(self, text: str) -> SendMessageRequest:
        """Build a SendMessageRequest with a user message."""
        req = SendMessageRequest()
        req.message.message_id = str(uuid4())
        req.message.role = _ROLE_USER
        part = req.message.parts.add()
        part.text = text
        if self.session.context_id:
            req.message.context_id = self.session.context_id
        if self.session.task_id and self.session.should_continue_task():
            req.message.task_id = self.session.task_id
        return req

    def _record_and_extract(self, event: StreamResponse) -> str | None:
        """
        Handle one StreamResponse from the async iterator.
        StreamResponse.payload oneof: task | message | status_update | artifact_update
        """
        which = event.WhichOneof('payload')

        if which == 'task':
            task: Task = event.task
            self.session.task_id = task.id
            if task.status.state:
                self.session.task_state = task.status.state
            if task.artifacts:
                for artifact in task.artifacts:
                    text = self._text_from_parts(list(artifact.parts))
                    if text:
                        self.session.artifact_text.append(text)
                        return text
            if task.status.message.parts:
                text = self._text_from_parts(list(task.status.message.parts))
                if text:
                    self.session.status_text.append(text)
                    return text

        elif which == 'status_update':
            update: TaskStatusUpdateEvent = event.status_update
            self.session.task_id = update.task_id
            self.session.context_id = update.context_id
            if update.status.state:
                self.session.task_state = update.status.state
            if update.status.message.parts:
                text = self._text_from_parts(list(update.status.message.parts))
                if text:
                    self.session.status_text.append(text)
                    return text

        elif which == 'artifact_update':
            update: TaskArtifactUpdateEvent = event.artifact_update
            self.session.task_id = update.task_id
            self.session.context_id = update.context_id
            if update.artifact.parts:
                text = self._text_from_parts(list(update.artifact.parts))
                if text:
                    self.session.artifact_text.append(text)
                    return text

        elif which == 'message':
            msg: Message = event.message
            if msg.context_id:
                self.session.context_id = msg.context_id
            if msg.task_id:
                self.session.task_id = msg.task_id
            text = self._text_from_parts(list(msg.parts))
            if text:
                self.session.message_text.append(text)
                return text

        return None

    def _text_from_parts(self, parts: list) -> str | None:
        """Extract text from a list of protobuf Part instances."""
        if not parts:
            return None
        texts = []
        for part in parts:
            which = part.WhichOneof('content')
            if which == 'text' and part.text:
                texts.append(part.text)
        return "\n".join(texts) if texts else None

    def _best_response_text(self) -> str:
        if self.session.artifact_text:
            return self.session.artifact_text[-1]
        if self.session.status_text:
            return self.session.status_text[-1]
        if self.session.message_text:
            return self.session.message_text[-1]
        return "Remote agent completed without returning text."


# ── Card builder ──────────────────────────────────────────────────────────────

def _build_agent_card(base_url: str) -> AgentCard:
    """Build a minimal AgentCard for JSONRPC at base_url (1.0.x protobuf API)."""
    return AgentCard(
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url=base_url + "/")
        ],
        capabilities=AgentCapabilities(),
        default_input_modes=[],
        default_output_modes=[],
        description="",
        skills=[],
        version="",
        name="",
    )


# ── Public entry point ────────────────────────────────────────────────────────

async def call_a2a_agent(base_url: str, message_text: str, timeout: int = 300) -> str:
    """
    Send *message_text* to an A2A agent at *base_url* via the a2a-sdk JSONRPC
    transport.  Returns the aggregated response text.

    base_url comes from agent.runtime["http_config"]["base_url"] — already in
    the execution payload after ASL deploy and LiteLLM registration.

    Args:
        base_url:     Deployed agent base URL (e.g. http://localhost:64629).
        message_text: Step description to send as the user message.
        timeout:      HTTP timeout in seconds.

    Raises:
        RuntimeError: On A2A client error.
    """
    base_url = base_url.rstrip("/")
    logger.info("[A2A] Sending message to agent at %s (%d chars)", base_url, len(message_text))

    agent_card = _build_agent_card(base_url)
    connection = RemoteAgentConnection(agent_card, base_url=base_url)
    result = await connection.send_message(message_text)

    logger.info("[A2A] Response received: %d chars", len(result))
    return result
