"""Request models for Execution Service API endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CreateJourneyRequest(BaseModel):
    """POST /v1/journeys — Create a new journey with optional payload."""

    phases: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Journey phases with steps, agents, skills, and dependencies. Empty for initial creation.",
    )


class UpdateJourneyRequest(BaseModel):
    """PATCH /v1/journeys/{journey_id} — Update journey payload."""

    phases: list[dict[str, Any]] = Field(
        ...,
        description="Updated journey phases",
    )


class ExecuteJourneyRequest(BaseModel):
    """POST /v1/journeys/{journey_id}/execute/stream — Execute journey.

    All fields are optional; omitting them runs the full journey.
    """

    phase_ids: list[str] | None = Field(
        None,
        description="Phase names to execute (e.g. ['Phase 1: Planning & Assessment'])",
    )
    step_ids: list[str] | None = Field(
        None,
        description="Step IDs to execute (e.g. ['Step: 1', 'Step: 3'])",
    )
    presigned_url: str | None = Field(
        None,
        description="Presigned URL to fetch file data from (e.g. BRD document for A2A agents)",
    )


class SendJourneyInputRequest(BaseModel):
    """POST /v1/journeys/{journey_id}/input — Send HITL input."""

    signal: str = Field(
        ...,
        description="Signal type: 'resume' | 'pause'",
    )
    step_id: str = Field(
        ...,
        description="Step ID this input applies to",
    )
    comment: str | None = Field(None, description="Optional human comment")
    payload: dict[str, Any] | None = Field(
        None,
        description="Additional payload (scenario-specific data)",
    )


class UpdateStepOutputRequest(BaseModel):
    """PUT /v1/journeys/{journey_id}/steps/{step_id}/output — Edit step output."""

    output: str = Field(
        ...,
        description="Updated output text for the step",
    )
