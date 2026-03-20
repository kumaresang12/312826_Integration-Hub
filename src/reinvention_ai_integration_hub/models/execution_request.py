"""
Direct execution request models for phase/step play-button execution.
"""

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

    The workflow_id identifies the approved workflow whose agent-matching payload
    was stored server-side during the planning phase. The backend retrieves the
    payload by workflow_id — no execution payload is sent by the client.

    This is the Canvas-compatible contract: Canvas emits { workflow_id, step_selection }
    and the backend owns the payload entirely.
    """

    workflow_id: str = Field(
        ...,
        description=(
            "ID of the approved workflow to execute. The execution payload is "
            "retrieved server-side from the workflow store."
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
