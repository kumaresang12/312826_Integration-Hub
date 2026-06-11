"""
A2A Step Executor
=================

Calls an A2A-compliant agent (generated and deployed via the ASL agent generator)
using the official ``a2a-sdk`` (>=0.3.x, Pydantic-based API).

Entry point:
    output_text = await call_a2a_agent(base_url, message_text, timeout=300)

The agent URL comes from agent.runtime["http_config"]["base_url"], populated
after ASL deploy.  We build a minimal SDK card from that URL (JSONRPC at POST /)
and send the message — no card discovery round-trip needed since we already have
the URL.

SDK API notes (0.3.x):
- ClientFactory.create(card) picks transport from card.preferred_transport
  (defaults to "JSONRPC").
- client.send_message(Message) -> AsyncIterator[tuple[Task, UpdateEvent] | Message]
  where ClientEvent = tuple[Task, UpdateEvent]
        UpdateEvent = TaskStatusUpdateEvent | TaskArtifactUpdateEvent | None
- Part is a RootModel wrapping TextPart / FilePart / DataPart.
- Role enum: Role.user / Role.agent
- TaskState: TaskState.submitted / .working / .input_required / .auth_required
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from uuid import uuid4

import httpx
from a2a.client import ClientConfig, ClientFactory
from a2a.client.client_factory import minimal_agent_card
from a2a.client.errors import A2AClientError
from a2a.types import (
    Artifact,
    Message,
    Part,
    Role,
    Task,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatusUpdateEvent,
    TextPart,
)

logger = logging.getLogger(__name__)


# ── Session state ─────────────────────────────────────────────────────────────

@dataclass
class _RemoteAgentSession:
    context_id: str | None = None
    task_id: str | None = None
    task_state: str | None = None
    artifact_text: list[str] = field(default_factory=list)
    status_text: list[str] = field(default_factory=list)
    message_text: list[str] = field(default_factory=list)

    def remember_task(self, task: Task) -> None:
        self.task_id = task.id
        self.context_id = task.context_id
        if task.status and task.status.state:
            self.task_state = task.status.state

    def should_continue_task(self) -> bool:
        return self.task_state in {
            TaskState.submitted,
            TaskState.working,
            TaskState.input_required,
            TaskState.auth_required,
        }


# ── Remote agent connection ───────────────────────────────────────────────────

class RemoteAgentConnection:
    """
    Wraps the a2a-sdk 0.3.x client to send a message to a remote A2A agent and
    stream back the aggregated text response.

    Mirrors agent_generator/orchestrator/app/remote_agent_connection.py,
    adapted for the Pydantic-based SDK.

    SDK 0.3.x streaming model:
      client.send_message(Message) -> AsyncIterator[ClientEvent | Message]
      ClientEvent = tuple[Task, UpdateEvent]
      UpdateEvent = TaskStatusUpdateEvent | TaskArtifactUpdateEvent | None
    """

    def __init__(self, agent_card, base_url: str | None = None):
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

        message = self._build_message(text)
        http_client = httpx.AsyncClient(timeout=300)
        config = ClientConfig(
            streaming=True,
            httpx_client=http_client,
            accepted_output_modes=self._accepted_output_modes(),
        )
        client = ClientFactory(config).create(self.agent_card)

        try:
            async with http_client:
                async for event in client.send_message(message):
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

    def _build_message(self, text: str) -> Message:
        """Build a Message, threading task/context IDs for conversation continuity."""
        return Message(
            message_id=str(uuid4()),
            role=Role.user,
            parts=[Part(root=TextPart(text=text))],
            context_id=self.session.context_id,
            task_id=(
                self.session.task_id
                if self.session.task_id and self.session.should_continue_task()
                else None
            ),
        )

    def _record_and_extract(self, event) -> str | None:
        """
        Handle one item from AsyncIterator[ClientEvent | Message].
        ClientEvent = tuple[Task, UpdateEvent]
          UpdateEvent = TaskStatusUpdateEvent | TaskArtifactUpdateEvent | None
        """
        if isinstance(event, tuple):
            task, update = event
            self.session.remember_task(task)

            # Prefer artifact text from the Task snapshot
            if task.artifacts:
                for artifact in task.artifacts:
                    text = self._text_from_parts(artifact.parts)
                    if text:
                        self.session.artifact_text.append(text)
                        return text

            # Fall back to status message text
            if task.status and task.status.message:
                text = self._text_from_message(task.status.message)
                if text:
                    self.session.status_text.append(text)
                    return text

            # Extract from the update delta if present
            if isinstance(update, TaskArtifactUpdateEvent):
                if update.artifact:
                    text = self._text_from_parts(update.artifact.parts)
                    if text:
                        self.session.artifact_text.append(text)
                        return text
            elif isinstance(update, TaskStatusUpdateEvent):
                if update.status and update.status.state:
                    self.session.task_state = update.status.state
                if update.context_id:
                    self.session.context_id = update.context_id
                if update.status and update.status.message:
                    text = self._text_from_message(update.status.message)
                    if text:
                        self.session.status_text.append(text)
                        return text

        elif isinstance(event, Message):
            if event.context_id:
                self.session.context_id = event.context_id
            if event.task_id:
                self.session.task_id = event.task_id
            text = self._text_from_message(event)
            if text:
                self.session.message_text.append(text)
                return text

        return None

    def _text_from_message(self, message: Message) -> str | None:
        if not message or not message.parts:
            return None
        return self._text_from_parts(message.parts)

    def _text_from_parts(self, parts) -> str | None:
        """Extract text from a list of Part (RootModel) instances."""
        if not parts:
            return None
        texts = []
        for part in parts:
            # Part is a RootModel; .root is the underlying TextPart/FilePart/DataPart
            inner = getattr(part, "root", part)
            if isinstance(inner, TextPart) and inner.text:
                texts.append(inner.text)
        return "\n".join(texts) if texts else None

    def _best_response_text(self) -> str:
        if self.session.artifact_text:
            return self.session.artifact_text[-1]
        if self.session.status_text:
            return self.session.status_text[-1]
        if self.session.message_text:
            return self.session.message_text[-1]
        return "Remote agent completed without returning text."


# ── Public entry point ────────────────────────────────────────────────────────

async def call_a2a_agent(base_url: str, message_text: str, timeout: int = 300) -> str:
    """
    Send *message_text* to an A2A agent at *base_url* via the a2a-sdk JSONRPC
    transport.  Returns the aggregated response text.

    We already have the URL from agent.runtime["http_config"]["base_url"] — no
    card discovery round-trip is needed.  A minimal SDK card is built from the
    URL; JSONRPC is served at POST / on the agent base URL.

    Args:
        base_url:     Deployed agent base URL (e.g. http://my-agent:9042).
        message_text: Step description to send as the user message.
        timeout:      HTTP timeout in seconds.

    Raises:
        RuntimeError: On A2A client error.
    """
    base_url = base_url.rstrip("/")
    logger.info("[A2A] Sending message to agent at %s (%d chars)", base_url, len(message_text))

    agent_card = minimal_agent_card(base_url)
    connection = RemoteAgentConnection(agent_card, base_url=base_url)
    result = await connection.send_message(message_text)

    logger.info("[A2A] Response received: %d chars", len(result))
    return result
