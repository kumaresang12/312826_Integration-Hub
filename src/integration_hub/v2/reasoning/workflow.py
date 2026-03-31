"""Workflow stage definitions and transition helpers for hub-side reasoning policy.

This module is the **single source of truth** for the workflow stage vocabulary.
Other packages (Canvas, Asset Marketplace, Enterprise Memory) fetch stages
dynamically from the Hub's ``GET /v2/workflow/stages`` endpoint at runtime.

Stage definitions are the *framework* the hub provides. Specific tool names,
instructions, and gate markers are declared by the frontend via ``_meta``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, cast

WorkflowStage = Literal["THINKING", "PLAN_READY", "APPROVED", "COMPLETE"]
ALL_WORKFLOW_STAGES: tuple[WorkflowStage, ...] = (
    "THINKING",
    "PLAN_READY",
    "APPROVED",
    "COMPLETE",
)
ALL_WORKFLOW_STAGES_SET: frozenset[str] = frozenset(ALL_WORKFLOW_STAGES)
DEFAULT_STAGE: WorkflowStage = "THINKING"

SAVE_GATE = "is_saved"
PLAN_GATE = "has_plan"
JOURNEY_GATE = "has_journey"

GATE_GUIDANCE: dict[str, str] = {
    PLAN_GATE: "Create a plan to satisfy this requirement.",
    JOURNEY_GATE: "Create a journey visualization to satisfy this requirement.",
    SAVE_GATE: "Save the project to satisfy this requirement.",
}

STAGE_PREAMBLE: str = (
    "The workflow progresses through stages. Each stage gates which tools "
    "are available. After completing the prerequisites for the current "
    "stage, advance the workflow to move forward. Do not attempt to use "
    "tools that belong to a later stage without advancing first."
)


@dataclass(frozen=True)
class StageConfig:
    """Per-stage instructions and MCP enablement."""

    instructions: str
    mcp_enabled: bool


@dataclass(frozen=True)
class StageDefinition:
    """Workflow stage definition and legal transitions."""

    name: WorkflowStage
    config: StageConfig
    next_stage: WorkflowStage | None
    return_targets: tuple[WorkflowStage, ...]
    gates: tuple[str, ...] = ()


DEFAULT_STAGES: tuple[StageDefinition, ...] = (
    StageDefinition(
        name="THINKING",
        config=StageConfig(
            instructions=(
                "You are in the THINKING stage. "
                "CRITICAL FIRST STEP: When the user makes a task request (not a greeting), "
                "you MUST first call list_marketplace_tools to discover what MCP tools are available. "
                "These tools are what actually EXECUTE tasks. "
                "After reviewing available tools, determine if the user's request can be fulfilled "
                "with the available tools. "
                "If NO relevant MCP tools exist for the user's task, inform the user that you cannot "
                "proceed because the required capabilities are not available. DO NOT create a plan. "
                "If relevant MCP tools exist, THEN proceed to analyze the request, explore context, "
                "and formulate a plan. "
                "Once you have created a plan with available tools, advance the workflow to move to PLAN_READY."
            ),
            mcp_enabled=True,
        ),
        next_stage="PLAN_READY",
        return_targets=(),
    ),
    StageDefinition(
        name="PLAN_READY",
        config=StageConfig(
            instructions=(
                "You are in the PLAN_READY stage. "
                "A plan exists and is ready for review. Refine, visualize, or "
                "prepare it for implementation. "
                "Create a journey visualization and save the project. "
                "Once both are done, advance the workflow to move to APPROVED."
            ),
            mcp_enabled=True,
        ),
        next_stage="APPROVED",
        return_targets=("THINKING",),
        gates=(PLAN_GATE,),
    ),
    StageDefinition(
        name="APPROVED",
        config=StageConfig(
            instructions=(
                "You are in the APPROVED stage. "
                "The user has signed off on the plan. "
                "If the plan is journey-based: the journey was already created and agents "
                "were already mapped in PLAN_READY. Do NOT create a new journey file, "
                "do NOT call create_journey, and do NOT recreate or rewrite the existing "
                "journey. Call publish_journey_agent with the existing journey, then call "
                "run_journey_agent to execute it. "
                "If the plan is code-based: write and create source files as needed. "
                "When implementation is complete, advance the workflow to COMPLETE. "
                "Do NOT call create_agent in this stage — all agents must already "
                "be created and mapped from PLAN_READY. "
                "Use search_agents to find existing agents."
            ),
            mcp_enabled=True,
        ),
        next_stage="COMPLETE",
        return_targets=("PLAN_READY", "THINKING"),
        gates=(SAVE_GATE, JOURNEY_GATE),
    ),
    StageDefinition(
        name="COMPLETE",
        config=StageConfig(
            instructions=(
                "You are in the COMPLETE stage. "
                "The workflow is finished. Discuss results with the user or "
                "return to a previous stage if changes are needed."
            ),
            mcp_enabled=True,
        ),
        next_stage=None,
        return_targets=("APPROVED",),
    ),
)

_STAGES_BY_NAME = {stage.name: stage for stage in DEFAULT_STAGES}


def normalize_stage(raw: str | None) -> WorkflowStage:
    """Normalize unknown stage text to a known stage value.

    Args:
        raw: Raw stage string to normalize.

    Returns:
        The matched ``WorkflowStage``, or ``THINKING`` if unknown.
    """
    if raw in _STAGES_BY_NAME:
        return cast("WorkflowStage", raw)
    return "THINKING"


def get_stage_definition(stage: WorkflowStage) -> StageDefinition:
    """Get definition for a stage.

    Args:
        stage: The stage to look up.

    Returns:
        The ``StageDefinition`` for the given stage.
    """
    return _STAGES_BY_NAME[stage]


def get_stage_config(stage: WorkflowStage) -> StageConfig:
    """Get config for a stage.

    Args:
        stage: The stage to look up.

    Returns:
        The ``StageConfig`` for the given stage.
    """
    return get_stage_definition(stage).config


def can_advance(stage: WorkflowStage) -> WorkflowStage | None:
    """Return the next stage if advancement is possible.

    Args:
        stage: The current stage.

    Returns:
        The next ``WorkflowStage``, or ``None`` if at the end.
    """
    return get_stage_definition(stage).next_stage


def get_return_targets(stage: WorkflowStage) -> tuple[WorkflowStage, ...]:
    """Return the stages that are valid return targets from the given stage.

    Args:
        stage: The current stage.

    Returns:
        A tuple of valid target stages for returning (empty when at the first stage).
    """
    return get_stage_definition(stage).return_targets


def gates_for_next_stage(stage: WorkflowStage) -> tuple[str, ...]:
    """Return gate names required to advance from ``stage``.

    Args:
        stage: The current stage.

    Returns:
        A tuple of gate names that must be satisfied to advance.
    """
    next_stage = can_advance(stage)
    if not next_stage:
        return ()
    return get_stage_definition(next_stage).gates


def serialize_workflow_graph() -> dict[str, object]:
    """Serialize the full workflow graph for the ``GET /v2/workflow/graph`` endpoint.

    Returns a dict with ``stages`` (list of stage dicts with transitions and
    gates), ``gate_guidance``, and ``default_stage``.
    """
    stages: list[dict[str, object]] = []
    for defn in DEFAULT_STAGES:
        stages.append(
            {
                "name": defn.name,
                "next_stage": defn.next_stage,
                "return_targets": list(defn.return_targets),
                "gates": list(defn.gates),
            }
        )

    stage_gates_map: dict[str, list[str]] = {}
    for defn in DEFAULT_STAGES:
        if defn.gates:
            stage_gates_map[defn.name] = list(defn.gates)

    return {
        "stages": stages,
        "gate_guidance": {name: {"guidance": text} for name, text in GATE_GUIDANCE.items()},
        "stage_gates": stage_gates_map,
        "default_stage": DEFAULT_STAGE,
    }
