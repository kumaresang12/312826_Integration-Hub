"""Workflow state persistence port and direct DB adapter.

Defines the ``WorkflowStateRepository`` protocol (port) for reading and
writing per-project workflow stage, and provides ``DirectWorkflowStateRepository``
which implements it via :class:`integration_hub.v2.memory.repository.MemoryRepository`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from integration_hub.v2.reasoning.workflow import WorkflowStage, normalize_stage

if TYPE_CHECKING:
    from integration_hub.v2.memory.repository import MemoryRepository


class WorkflowStateRepository(Protocol):
    """Port for reading and writing workflow stage per project."""

    async def get_stage(self, project_hash: str) -> WorkflowStage | None:
        """Return the current workflow stage, or ``None`` if the project doesn't exist."""
        ...

    async def save_stage(self, project_hash: str, stage: str) -> None:
        """Persist a new workflow stage value."""
        ...


class DirectWorkflowStateRepository:
    """Adapter that reads/writes workflow state via PostgreSQL (MemoryRepository)."""

    def __init__(self, repo: MemoryRepository) -> None:
        self._repo = repo

    async def get_stage(self, project_hash: str) -> WorkflowStage | None:
        state = await self._repo.get_project_state(project_hash)
        if state is None:
            return None
        return normalize_stage(state.workflow_stage)

    async def save_stage(self, project_hash: str, stage: str) -> None:
        await self._repo.upsert_project_state(project_hash=project_hash, workflow_stage=stage)
