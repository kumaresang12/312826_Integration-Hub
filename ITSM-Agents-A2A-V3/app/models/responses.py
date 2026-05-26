"""A2A protocol response models."""

from typing import Any

from pydantic import BaseModel, Field


class A2AArtifactPart(BaseModel):
    """A single part of an A2A artifact."""

    type: str = "text"  # text, data
    text: str | None = None
    data: dict[str, Any] | None = None
    mimeType: str | None = None


class A2AArtifact(BaseModel):
    """A2A artifact (output)."""

    name: str = "result"
    parts: list[A2AArtifactPart] = Field(default_factory=list)


class A2ATaskStatus(BaseModel):
    """Status of an A2A task."""

    state: str = "completed"  # completed, failed, input-required
    message: str | None = None


class A2ATaskResult(BaseModel):
    """Result of an A2A task execution."""

    id: str | None = None
    status: A2ATaskStatus = Field(default_factory=A2ATaskStatus)
    artifacts: list[A2AArtifact] = Field(default_factory=list)


class A2AResponse(BaseModel):
    """A2A JSON-RPC 2.0 response."""

    jsonrpc: str = "2.0"
    id: str | int | None = None
    result: A2ATaskResult | None = None
    error: dict[str, Any] | None = None


class A2AErrorResponse(BaseModel):
    """A2A JSON-RPC 2.0 error response."""

    jsonrpc: str = "2.0"
    id: str | int | None = None
    error: dict[str, Any] = Field(default_factory=lambda: {"code": -32000, "message": "Internal error"})
