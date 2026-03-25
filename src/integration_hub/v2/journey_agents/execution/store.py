"""In-memory execution store with a swappable Protocol boundary.

The ``ExecutionStore`` protocol defines the persistence contract.
``InMemoryExecutionStore`` is a dict-backed implementation suitable
for development; swap it for a Temporal-backed or DB-backed store
by implementing the same protocol.
"""

from __future__ import annotations

import asyncio
import copy
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .types import WorkflowExecution


class ExecutionStore(Protocol):
    """Persistence boundary for workflow executions."""

    async def create(self, execution: WorkflowExecution) -> str:
        """Persist a new execution and return its ID."""
        ...

    async def get(self, execution_id: str) -> WorkflowExecution | None:
        """Retrieve an execution by ID, or ``None`` if not found."""
        ...

    async def update(self, execution: WorkflowExecution) -> None:
        """Overwrite an existing execution's state."""
        ...

    async def list_all(self) -> list[WorkflowExecution]:
        """Return all tracked executions (most recent first)."""
        ...


class InMemoryExecutionStore:
    """Dict-backed ``ExecutionStore`` with asyncio lock for safety."""

    def __init__(self) -> None:
        self._executions: dict[str, WorkflowExecution] = {}
        self._lock = asyncio.Lock()

    async def create(self, execution: WorkflowExecution) -> str:
        async with self._lock:
            self._executions[execution.id] = execution
        return execution.id

    async def get(self, execution_id: str) -> WorkflowExecution | None:
        async with self._lock:
            ex = self._executions.get(execution_id)
            return copy.deepcopy(ex) if ex else None

    async def update(self, execution: WorkflowExecution) -> None:
        async with self._lock:
            self._executions[execution.id] = execution

    async def list_all(self) -> list[WorkflowExecution]:
        async with self._lock:
            ordered = sorted(
                self._executions.values(),
                key=lambda e: e.started_at,
                reverse=True,
            )
            return [copy.deepcopy(e) for e in ordered]
