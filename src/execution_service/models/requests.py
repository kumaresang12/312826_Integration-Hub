"""Request models for Execution Service API endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import AliasChoices, BaseModel, Field


class CreateJourneyRequest(BaseModel):
    """POST /v1/journeys — Create a new journey with optional payload."""

    phases: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Journey phases with steps, agents, skills, and dependencies. Empty for initial creation.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Optional journey-level metadata. Persisted alongside phases "
            "and propagated to each step's execution context (via "
            "`StepContext.metadata`). Used to flow values like the ITSM "
            "project repository URL/branch/token (parsed from "
            "PROJECT_CONTEXT) end-to-end without echoing them into "
            "chat-visible step descriptions."
        ),
    )


class UpdateJourneyRequest(BaseModel):
    """PATCH /v1/journeys/{journey_id} — Update journey payload."""

    phases: list[dict[str, Any]] = Field(
        ...,
        description="Updated journey phases",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Optional journey-level metadata (same semantics as on "
            "create). Merged into the stored payload so it survives "
            "across PATCH calls and reaches the executor."
        ),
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
    presigned_urls: list[str] | None = Field(
        None,
        description="Presigned URLs to fetch file data from and provide as file context to agents",
    )
    conversation_summary: str | None = Field(
        None,
        description=(
            "Optional conversation summary text propagated to downstream execution "
            "metadata. Used only as additional context for pre-payload LLM "
            "argument/input-schema preparation, not sent as a direct agent input field."
        ),
    )
    locale: str | None = Field(
        None,
        validation_alias=AliasChoices("preferredLanguage", "locale"),
        description=(
            "Preferred language for system-generated execution event messages. "
            "Accepts either `preferredLanguage` (Canvas contract) or `locale` "
            "for backward compatibility."
        ),
    )


class SendJourneyInputRequest(BaseModel):
    """POST /v1/journeys/{journey_id}/input — Send HITL input."""

    signal: str = Field(
        ...,
        description="Signal type: 'resume' | 'pause'",
    )
    step_id: str | None = Field(
        None,
        description="Step ID this input applies to (not required for manual pause/resume)",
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
