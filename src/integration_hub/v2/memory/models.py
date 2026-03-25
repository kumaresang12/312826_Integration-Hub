"""Domain models for enterprise memory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

MemoryKind = Literal["file", "summary", "conversation", "journey", "project", "note", "agent"]

ALL_MEMORY_KINDS: tuple[MemoryKind, ...] = (
    "file",
    "summary",
    "conversation",
    "journey",
    "project",
    "note",
    "agent",
)


@dataclass(frozen=True)
class MemoryRecord:
    """A single memory artifact stored in the database."""

    id: UUID
    title: str
    content: str
    kind: MemoryKind
    tags: list[str]
    project_id: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class ProjectState:
    """Workflow state for a project, keyed by a deterministic hash."""

    project_hash: str
    workflow_stage: str
    project_name: str | None
    created_at: datetime
    updated_at: datetime
