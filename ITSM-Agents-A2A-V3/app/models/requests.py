"""A2A protocol request models."""

from typing import Any

from pydantic import BaseModel, Field


class A2AMessagePart(BaseModel):
    """A single part of an A2A message."""

    type: str = "text"  # text, data, file
    text: str | None = None
    data: dict[str, Any] | None = None
    mimeType: str | None = None


class A2AMessage(BaseModel):
    """A2A protocol message."""

    role: str = "user"
    parts: list[A2AMessagePart] = Field(default_factory=list)


class A2ATaskParams(BaseModel):
    """Parameters for an A2A task."""

    id: str | None = None
    message: A2AMessage | None = None
    metadata: dict[str, Any] | None = None


class A2ARequest(BaseModel):
    """A2A JSON-RPC 2.0 request."""

    jsonrpc: str = "2.0"
    id: str | int | None = None
    method: str = "message/send"
    params: A2ATaskParams | dict[str, Any] = Field(default_factory=dict)
