from __future__ import annotations

from typing import Protocol

from reinvention_ai_integration_hub.models.planning import Workflow


class WorkflowRepository(Protocol):
    """Abstract repository interface for Workflow persistence."""

    def save(self, workflow: Workflow) -> None:
        """Persist or update the given workflow."""

    def get(self, workflow_id: str) -> Workflow | None:
        """Return stored Workflow or None if not found."""
