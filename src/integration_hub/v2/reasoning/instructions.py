"""System instruction assembly for hub-side policy."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .workflow import STAGE_PREAMBLE, get_stage_config

HUB_TOOLS_INSTRUCTION: str = (
    "The following Integration Hub tools are available in addition to tools "
    "returned by list_marketplace_tools:\n"
    "- create_agent: Register a new single-responsibility agent (PLAN_READY only). "
    "MANDATORY: call list_agents first, review ALL existing agents, decide the COMPLETE list "
    "of agents needed, save that list to memory, THEN create them all in sequence.\n"
    "- publish_journey_agent: Package a completed journey into a reusable agent. MUST be called before run_journey_agent.\n"
    "- advance_workflow: Move the workflow forward to the next stage.\n"
    "- return_workflow: Move the workflow back to a previous stage.\n"
    "- run_journey_agent: Execute a published journey agent as a background workflow. Requires publish_journey_agent first.\n"
    "- get_execution_status: Check the status of a workflow execution.\n"
    "- list_executions: List all workflow executions with summary status.\n"
    "- save_project: Register or update a project in enterprise memory.\n"
    "- save_memory: Persist artifacts (plans, notes, code) in enterprise memory.\n"
    "- search_memory: Search stored artifacts by query, kind, tags, or project.\n"
    "- get_memory: Retrieve a specific memory by ID.\n"
    "- get_workflow_stage: Return the current workflow stage for a project.\n"
    "- list_agents: List all agents registered on the marketplace.\n"
    "- search_agents: Search registered agents by name or description.\n"
    "- list_marketplace_tools: List all MCP tools available through the gateway.\n"
    "- search_marketplace_tools: Search available MCP tools by name or description."
)

if TYPE_CHECKING:
    from .registry import ReasoningRegistry
    from .workflow import WorkflowStage


def coerce_system_text(raw_system: object) -> str:
    """Convert Anthropic ``system`` payload variants into plain text.

    Handles both the plain string form and the structured content-block
    list form (``[{"type": "text", "text": "..."}]``).

    Args:
        raw_system: The ``system`` field from an Anthropic request body.

    Returns:
        Concatenated text content, or empty string for unrecognised shapes.
    """
    if isinstance(raw_system, str):
        return raw_system.strip()

    if isinstance(raw_system, list):
        parts: list[str] = []
        for item in raw_system:
            if isinstance(item, dict) and item.get("type") == "text":
                text = item.get("text")
                if isinstance(text, str) and text.strip():
                    parts.append(text.strip())
        return "\n\n".join(parts)

    return ""


def _dedupe_sections(sections: list[str]) -> list[str]:
    """Drop empty/duplicate instruction sections while preserving order."""
    seen: set[str] = set()
    unique: list[str] = []
    for section in sections:
        text = section.strip()
        if not text or text in seen:
            continue
        seen.add(text)
        unique.append(text)
    return unique


def build_system_instructions(
    *,
    registry: ReasoningRegistry,
    stage: WorkflowStage,
    tool_names: set[str],
    existing_system: object,
) -> str:
    """Build final system instructions for an Anthropic request.

    The hub-generated workflow/tool instructions are prepended to any incoming
    system text so policy remains authoritative.

    Args:
        registry: Tool metadata registry built from ``_meta`` on each tool.
        stage: Current workflow stage for stage-specific instructions.
        tool_names: Names of tools available in this turn (for instruction injection).
        existing_system: The ``system`` field from the incoming Anthropic payload.

    Returns:
        Concatenated system instruction string with deduplication applied.
    """
    generated_sections: list[str] = [
        STAGE_PREAMBLE,
        get_stage_config(stage).instructions,
        *registry.render_instructions(tool_names),
        HUB_TOOLS_INSTRUCTION,
    ]
    incoming = coerce_system_text(existing_system)
    if incoming:
        generated_sections.append(incoming)

    return "\n\n".join(_dedupe_sections(generated_sections))


def build_first_prompt_mandate(project_hash: str) -> str:
    """Build the mandatory first-step instruction block for a new session.

    This text is prepended to the final system prompt *after* agent routing so
    it appears before the agent persona and all other instructions.  Keeping
    it at position 0 ensures the model executes registration before anything
    else.

    Args:
        project_hash: Deterministic project identifier from Canvas.

    Returns:
        Instruction block requiring project registration, stage retrieval,
        and context hydration.
    """
    return (
        "MANDATORY FIRST STEP — You MUST complete these actions in order "
        "before responding to the user:\n"
        f'1. Register the project in memory using project_hash="{project_hash}".\n'
        "2. Retrieve the current workflow stage using the same project_hash.\n"
        f'3. Search stored context for this project using project_id="{project_hash}" '
        "(plans, summaries, notes, journeys).\n"
        "After these calls complete, use the results to orient your response. "
        "If stored context is found, reference it so the user knows you have context.\n"
        "Ensure the project is saved before you call advance_workflow or return_workflow."
    )


def normalize_tool_name(tool: object) -> str | None:
    """Extract a tool name from an Anthropic tool schema dict.

    Args:
        tool: A tool definition dict (expected to have a ``name`` string field).

    Returns:
        The tool name string, or ``None`` if the input is not a dict or lacks a name.
    """
    if not isinstance(tool, dict):
        return None
    raw_name = tool.get("name")
    return raw_name if isinstance(raw_name, str) and raw_name else None
