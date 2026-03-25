"""Compile a journey graph into a reusable workflow definition and AgentCard.

The compiler transforms the raw journey node/edge graph (as sent by
Canvas) into a ``WorkflowDefinition`` and a matching ``AgentCard``
that can be registered on the Hub and Asset Marketplace.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from integration_hub.v2.agents.definitions import AgentCard

from .types import (
    ActivityDefinition,
    EdgeDefinition,
    JourneyAgentSkill,
    WorkflowDefinition,
)

if TYPE_CHECKING:
    from integration_hub.v2.reasoning.workflow import WorkflowStage


def _extract_activities(nodes: list[dict[str, object]]) -> tuple[ActivityDefinition, ...]:
    """Walk journey nodes and build activity definitions."""
    activities: list[ActivityDefinition] = []
    for node in nodes:
        data = node.get("data") or {}
        if not isinstance(data, dict):
            data = {}

        node_type = str(node.get("type", data.get("type", "journeyStep")))
        if node_type == "journeyPhase":
            continue

        if node_type == "agent":
            name = str(data.get("label", data.get("name", "")))
            description = str(data.get("description", ""))
        else:
            name = str(data.get("stepName", data.get("label", data.get("name", ""))))
            description = str(data.get("stepDescription", data.get("description", "")))

        raw_reqs = data.get("contextRequirements", ())
        ctx_reqs = (
            tuple(r for r in raw_reqs if isinstance(r, str))
            if isinstance(raw_reqs, (list, tuple))
            else ()
        )

        agent_mapping = data.get("agentMapping")
        mapped_agent: str | None = None
        if isinstance(agent_mapping, dict):
            mapped_agent = agent_mapping.get("agentName") or agent_mapping.get("agentId")
        elif isinstance(agent_mapping, str):
            mapped_agent = agent_mapping

        tool_mapping = data.get("toolMapping")
        mapped_tool: str | None = None
        if isinstance(tool_mapping, dict):
            mapped_tool = tool_mapping.get("toolId")
        elif isinstance(tool_mapping, str):
            mapped_tool = tool_mapping

        activities.append(
            ActivityDefinition(
                id=str(node.get("id", "")),
                name=name,
                description=description,
                node_type=node_type,
                mapped_agent=mapped_agent if isinstance(mapped_agent, str) else None,
                mapped_tool=mapped_tool if isinstance(mapped_tool, str) else None,
                context_requirements=ctx_reqs,
                context_output=data.get("contextOutput")
                if isinstance(data.get("contextOutput"), str)
                else None,
            )
        )
    return tuple(activities)


def _extract_edges(edges: list[dict[str, object]]) -> tuple[EdgeDefinition, ...]:
    """Walk journey edges and build edge definitions."""
    return tuple(
        EdgeDefinition(
            id=str(edge.get("id", "")),
            source=str(edge.get("source", "")),
            target=str(edge.get("target", "")),
            label=edge.get("label") if isinstance(edge.get("label"), str) else None,
            condition=edge.get("condition") if isinstance(edge.get("condition"), str) else None,
            context_mapping=edge.get("contextMapping")
            if isinstance(edge.get("contextMapping"), str)
            else None,
        )
        for edge in edges
    )


def _derive_skills(
    agent_name: str,
    activities: tuple[ActivityDefinition, ...],
) -> tuple[JourneyAgentSkill, ...]:
    """Derive A2A skills from the activity list.

    One skill per step-type activity, with tags from the activity's context output.
    """
    skills: list[JourneyAgentSkill] = []
    for activity in activities:
        tags = list(activity.context_requirements)
        if activity.context_output:
            tags.append(activity.context_output)
        skills.append(
            JourneyAgentSkill(
                id=f"{agent_name}-{activity.id}",
                name=activity.name,
                description=activity.description or f"Execute the '{activity.name}' step.",
                tags=tuple(tags),
            )
        )
    return tuple(skills)


def _generate_system_prompt(
    agent_name: str,
    description: str,
    journey_name: str,
    activities: tuple[ActivityDefinition, ...],
    edges: tuple[EdgeDefinition, ...],
) -> str:
    """Build a structured system prompt describing the workflow."""
    lines = [
        f"You are {agent_name}, a journey-based composite agent.",
        f"Description: {description}",
        f"Journey: {journey_name}",
        "",
        "## Workflow Steps",
    ]

    for i, activity in enumerate(activities, 1):
        mapped = ""
        if activity.mapped_agent:
            mapped = f" [delegates to agent: {activity.mapped_agent}]"
        elif activity.mapped_tool:
            mapped = f" [uses tool: {activity.mapped_tool}]"
        lines.append(f"{i}. {activity.name} ({activity.node_type}){mapped}")
        if activity.description:
            lines.append(f"   {activity.description}")
        if activity.context_requirements:
            lines.append(f"   Requires: {', '.join(activity.context_requirements)}")
        if activity.context_output:
            lines.append(f"   Produces: {activity.context_output}")

    if edges:
        lines.append("")
        lines.append("## Context Threading")
        for edge in edges:
            label_part = f" ({edge.label})" if edge.label else ""
            mapping_part = f" — context: {edge.context_mapping}" if edge.context_mapping else ""
            condition_part = f" [when: {edge.condition}]" if edge.condition else ""
            lines.append(
                f"- {edge.source} -> {edge.target}{label_part}{mapping_part}{condition_part}"
            )

    lines.append("")
    lines.append(
        "Execute each step in order. Thread context between steps as specified. "
        "Inputs flow as normal conversation — ask the user when information is missing."
    )
    return "\n".join(lines)


def compile_journey(
    agent_name: str,
    description: str,
    journey_name: str,
    nodes: list[dict[str, object]],
    edges: list[dict[str, object]],
    stages: tuple[WorkflowStage, ...],
    categories: tuple[str, ...] | None = None,
    source_project: str | None = None,
) -> tuple[WorkflowDefinition, AgentCard]:
    """Compile a journey graph into a reusable workflow definition and card.

    Returns:
        A tuple of ``(WorkflowDefinition, AgentCard)`` ready for
        persistence and registration.
    """
    activities = _extract_activities(nodes)
    edge_defs = _extract_edges(edges)
    skills = _derive_skills(agent_name, activities)
    system_prompt = _generate_system_prompt(
        agent_name, description, journey_name, activities, edge_defs
    )

    definition = WorkflowDefinition(
        name=agent_name,
        version="1.0",
        description=description,
        journey_name=journey_name,
        activities=activities,
        edges=edge_defs,
        skills=skills,
        system_prompt=system_prompt,
        source_project=source_project,
        created_at=datetime.now(UTC).isoformat(),
    )

    resolved_categories = categories or (agent_name,)
    card = AgentCard(
        name=agent_name,
        description=description,
        stages=cast("tuple[WorkflowStage, ...]", stages),
        system=system_prompt,
        categories=resolved_categories,
    )

    return definition, card
