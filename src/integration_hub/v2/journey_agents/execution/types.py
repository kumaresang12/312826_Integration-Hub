"""Runtime state types for workflow execution.

These types represent the mutable execution state that a real Temporal
backend would own.  They are self-contained — no imports from the
parent ``journey_agents/types.py`` compile-time definitions.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum


class ExecutionStatus(str, Enum):
    """Lifecycle states for workflows and activities."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ActivityExecution:
    """Mutable runtime state of a single activity within a workflow run."""

    activity_id: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    result: str | None = None
    error: str | None = None
    started_at: str | None = None
    completed_at: str | None = None


@dataclass
class WorkflowExecution:
    """Mutable runtime state of an entire workflow run."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    workflow_id: str = ""
    workflow_name: str = ""
    journey_name: str = ""
    status: ExecutionStatus = ExecutionStatus.PENDING
    activities: dict[str, ActivityExecution] = field(default_factory=dict)
    context: dict[str, str] = field(default_factory=dict)
    input_message: str = ""
    started_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    completed_at: str | None = None
    error: str | None = None
