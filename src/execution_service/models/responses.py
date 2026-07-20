"""Response models for Execution Service API endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CreateJourneyResponse(BaseModel):
    """POST /v1/journeys response."""

    journey_id: str
    status: str = "created"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UpdateJourneyResponse(BaseModel):
    """PATCH /v1/journeys/{journey_id} response."""

    journey_id: str
    status: str = "updated"


class JourneyStateResponse(BaseModel):
    """GET /v1/journeys/{journey_id} response."""

    journey_id: str
    status: str
    current_step: str | None = None
    steps_completed: int = 0
    steps_failed: int = 0
    steps_skipped: int = 0
    total_steps: int = 0
    awaiting_selection: bool = False
    awaiting_approval_for: str | None = None
    indicative_context: dict[str, Any] | None = None


class JourneyPayloadResponse(BaseModel):
    """GET /v1/journeys/{journey_id}/payload response."""

    journey_id: str
    payload: dict[str, Any]
    created_at: datetime | None = None
    updated_at: datetime | None = None


class StepResultResponse(BaseModel):
    """GET /v1/journeys/{journey_id}/steps/{step_id} response."""

    step_id: str
    status: str
    output: str | None = None
    error: str | None = None
    duration_ms: int | None = None
    agent_used: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    events: list[dict[str, Any]] = Field(default_factory=list)


class CancelJourneyResponse(BaseModel):
    """DELETE /v1/journeys/{journey_id} response."""

    status: str = "ok"
    journey_id: str
    action: str = "cancelled"


class SendInputResponse(BaseModel):
    """POST /v1/journeys/{journey_id}/input response."""

    status: str = "ok"
    journey_id: str
    signal: str
    step_id: str | None = None


class CloneJourneyResponse(BaseModel):
    """POST /v1/journeys/{journey_id}/clone response."""

    source_journey_id: str
    cloned_journey_id: str
    cloned_status: str
    steps_cloned: int = 0
