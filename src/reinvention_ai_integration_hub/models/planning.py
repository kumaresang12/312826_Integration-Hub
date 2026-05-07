"""
Planning domain models for Cluster 4 — Planning & Reasoning.

Stage A: Governed Planning Shell
  - WorkflowState enum + lifecycle
  - Plan, PlanPhase, PlanStep, ValidationResult
  - API request/response shapes

Stage B+: planner tools, DAG, memory — added here as we progress.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class WorkflowState(str, Enum):
    """
    Formal lifecycle states for a workflow.
    Transitions are enforced by WorkflowStateMachine — never set .state directly.

    Stage A covers: THINKING → PLAN_READY → APPROVED
    COMPLETE / LIVE / PAUSED are defined now so the state machine is complete,
    but the endpoints that trigger those transitions come in later stages.
    """

    THINKING = "THINKING"  # LLM is generating a plan
    PLAN_READY = "PLAN_READY"  # Plan generated + validated, awaiting user review
    APPROVED = "APPROVED"  # User has signed off, ready for execution
    COMPLETE = "COMPLETE"  # Passed testing (stub — Cluster 6 triggers this)
    LIVE = "LIVE"  # Running in production
    PAUSED = "PAUSED"  # Stopped by error or user action


class WorkflowType(str, Enum):
    """
    Classifies the kind of workflow, used to route it through the correct
    processing path.

    STANDARD         — normal M1 planning + EM retrieval + agent-matching flow.
    GENWIZARD_PROXY  — GenWizardProxy request (migration, greenfield, or
                       enhance/evolve); bypasses EM/planning and routes
                       directly through the GWP pipeline for every turn.
    """

    STANDARD = "STANDARD"
    GENWIZARD_PROXY = "GENWIZARD_PROXY"


class ValidationSeverity(str, Enum):
    ERROR = "ERROR"  # Hard block — plan cannot proceed to PLAN_READY
    WARNING = "WARNING"  # Soft — plan proceeds but user sees the issue
    INFO = "INFO"  # Informational only


# ---------------------------------------------------------------------------
# Core domain types
# ---------------------------------------------------------------------------


class ValidationResult(BaseModel):
    """Result of a single validation check on a PlanStep or the whole Plan."""

    severity: ValidationSeverity
    code: str  # Machine-readable e.g. "REGISTRY_MISS", "DAG_CYCLE"
    message: str  # Human-readable explanation
    step_id: str | None = None  # Which step caused this, if applicable


class PlanStep(BaseModel):
    """A single step inside a phase — step graph fields (depends_on, tool_id, is_parallelizable)."""

    id: str = Field(default_factory=lambda: f"step-{uuid.uuid4().hex[:8]}")
    step_number: str | None = None  # e.g. "Step: 1"
    step_name: str
    step_description: str | None = None
    tool_id: str | None = None  # toolId from registry  (Stage B validates existence)
    connector_id: str | None = None  # connectorId from registry
    depends_on: list[str] = Field(default_factory=list)  # List of PlanStep.id values
    inputs: dict[str, Any] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    is_parallelizable: bool = False  # Set True by validator when depends_on is empty
    validation_results: list[ValidationResult] = Field(default_factory=list)


class PlanSubPhase(BaseModel):
    """A named sub-phase (method group) that groups steps within a phase."""

    sub_phase_name: str  # e.g. "Blueprint", "Design", "Quality Engineering"
    steps: list[PlanStep] = Field(default_factory=list)


class PlanPhase(BaseModel):
    """A named phase that groups one or more sub-phases and/or steps (PlanStep objects)."""

    phase_name: str  # e.g. "Phase 1: Discovery & Assessment"
    sub_phases: list[PlanSubPhase] = Field(default_factory=list)
    steps: list[PlanStep] = Field(default_factory=list)  # Used when no sub-phases are present


class Plan(BaseModel):
    """The full structured plan output by the LLM and validated by PlanValidator."""

    id: str = Field(default_factory=lambda: f"plan-{uuid.uuid4().hex[:12]}")
    rationale: str
    phases: list[PlanPhase]
    validation_results: list[ValidationResult] = Field(default_factory=list)
    has_hard_errors: bool = False  # True if any ERROR-severity result exists
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def all_steps(self) -> list[PlanStep]:
        """Flatten all steps across all phases (and sub-phases) into a single ordered list."""
        result: list[PlanStep] = []
        for phase in self.phases:
            if phase.sub_phases:
                for sub_phase in phase.sub_phases:
                    result.extend(sub_phase.steps)
            else:
                result.extend(phase.steps)
        return result


class PlanSnapshot(BaseModel):
    """Immutable snapshot of a single plan version captured when its execution_payload is stored.

    Snapshots are append-only — they are never mutated after creation.  The
    version number is 1-based and monotonically increasing within a Workflow.
    """

    version: int                                     # 1, 2, 3 …
    execution_payload: dict[str, Any]                # the full agent-matching payload
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Workflow(BaseModel):
    """
    Top-level workflow entity.  Holds state machine position + the current plan.
    Stage A: in-memory only.  Stage B+: persisted to DB.
    """

    model_config = ConfigDict(use_enum_values=True)

    id: str = Field(default_factory=lambda: f"wf-{uuid.uuid4().hex[:12]}")
    tenant_id: str
    goal: str  # The user's original natural-language goal
    state: WorkflowState = WorkflowState.THINKING
    workflow_type: WorkflowType = WorkflowType.STANDARD
    plan: Plan | None = None
    # Stage B — clarification sub-phase (both live inside THINKING state)
    # pending_questions_xml: raw <metadata>...</metadata> XML block returned by the LLM,
    # ready to stream straight to the frontend — same format as journey_builder.md.
    pending_questions_xml: str | None = None
    clarification_answers: str | None = (
        None  # User's answers; combined with goal before final plan call
    )
    tool_call_log: list[dict[str, Any]] = Field(default_factory=list)
    retry_count: int = 0
    clarification_round: int = 0  # Tracks how many Q&A rounds have completed (capped at 2)
    execution_payload: dict[str, Any] | None = None  # Agent-matching payload stored at PLAN_READY; used by execute endpoint
    source_code: dict[str, str] | None = None  # Source files attached during planning (GWP); forwarded to planner at execution time
    gwp_task_type: str | None = None  # GWP sub-type: "migration", "greenfield", or "enhancement"
    # Version history — every call to store_execution_payload appends a new PlanSnapshot.
    # Version numbers are 1-based.  The latest version is plan_versions[-1] when non-empty.
    plan_versions: list[PlanSnapshot] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# API request / response shapes
# ---------------------------------------------------------------------------


class CreateWorkflowRequest(BaseModel):
    goal: str = Field(..., description="Natural-language description of what to automate.")


class WorkflowResponse(BaseModel):
    """Returned by all planning endpoints."""

    workflow_id: str
    state: WorkflowState
    plan: Plan | None = None
    message: str | None = None
