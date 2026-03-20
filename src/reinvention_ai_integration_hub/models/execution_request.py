"""
Direct execution request models for phase/step play-button execution.
"""

from typing import Any

from pydantic import BaseModel, Field


class StepSelection(BaseModel):
    """Identifies which steps or phases to execute.

    Both fields are optional and additive — you can specify step_ids, phases,
    or both. Omitting this model entirely (or passing null) runs all steps.
    """

    step_ids: list[str] = Field(
        default_factory=list,
        description="Explicit step IDs to execute (e.g. ['Step: 2', 'Step: 3'])",
    )
    phases: list[str] = Field(
        default_factory=list,
        description="Phase names whose steps should all be executed (e.g. ['Phase 1'])",
    )


class DirectExecutionRequest(BaseModel):
    """Request body for POST /v1/executions/stream.

    Carries the agent-matching payload produced during the planning phase
    alongside an optional step / phase selection. The execution_payload is
    the same structure returned in agentic_metadata.execution_payload from
    the chat completions endpoint.
    """

    execution_payload: dict[str, Any] = Field(
        ...,
        description=(
            "Agent-matching result payload. Must contain a 'matches' array where "
            "each entry has stepNumber, stepName, matchedAgentId, phase, agentMetadata, "
            "depends_on, and is_parallelizable fields."
        ),
    )
    step_selection: StepSelection | None = Field(
        default=None,
        description=(
            "Which steps or phases to execute. "
            "Omit or pass null to execute all steps in the payload."
        ),
    )
    conversation_id: str | None = Field(
        default=None,
        description="Optional conversation ID for correlation and logging.",
    )
    presigned_url: str | None = Field(
        default=None,
        description="Optional presigned URL to fetch context data before execution.",
    )
