"""Workflow definition types for journey-backed composite agents.

Types use Temporal-inspired naming (ActivityDefinition, EdgeDefinition,
WorkflowDefinition) so the execution layer can be swapped for a real
Temporal backend later.  ``JourneyAgentSkill`` follows the A2A protocol
naming convention.

Serialization helpers (``serialize`` / ``deserialize``) support
round-tripping through JSON for enterprise-memory persistence.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ActivityDefinition:
    """A single unit of work compiled from a journey node.

    Each journey step or agent node becomes an activity that
    the execution engine will run at runtime.
    """

    id: str
    name: str
    description: str
    node_type: str
    mapped_agent: str | None
    mapped_tool: str | None
    context_requirements: tuple[str, ...]
    context_output: str | None


@dataclass(frozen=True)
class EdgeDefinition:
    """Directed edge in the workflow graph with explicit context threading."""

    id: str
    source: str
    target: str
    label: str | None
    condition: str | None
    context_mapping: str | None


@dataclass(frozen=True)
class JourneyAgentSkill:
    """A2A AgentSkill derived from journey capabilities.

    Maps to the A2A AgentSkill spec: id, name, description, tags.
    """

    id: str
    name: str
    description: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class WorkflowDefinition:
    """Compiled journey graph ready for execution.

    This is the execution-ready representation of a journey.  The
    engine consumes this to run the workflow as a sequence of
    activities.
    """

    name: str
    version: str
    description: str
    journey_name: str
    activities: tuple[ActivityDefinition, ...]
    edges: tuple[EdgeDefinition, ...]
    skills: tuple[JourneyAgentSkill, ...]
    system_prompt: str
    source_project: str | None
    created_at: str


def serialize(definition: WorkflowDefinition) -> dict[str, Any]:
    """Convert a workflow definition to a JSON-serializable dict."""
    return asdict(definition)


def deserialize(data: dict[str, Any]) -> WorkflowDefinition:
    """Reconstruct a workflow definition from a JSON-parsed dict."""
    return WorkflowDefinition(
        name=data["name"],
        version=data["version"],
        description=data["description"],
        journey_name=data["journey_name"],
        activities=tuple(
            ActivityDefinition(
                id=t["id"],
                name=t["name"],
                description=t["description"],
                node_type=t["node_type"],
                mapped_agent=t.get("mapped_agent"),
                mapped_tool=t.get("mapped_tool"),
                context_requirements=tuple(t.get("context_requirements", ())),
                context_output=t.get("context_output"),
            )
            for t in data.get("activities", ())
        ),
        edges=tuple(
            EdgeDefinition(
                id=e["id"],
                source=e["source"],
                target=e["target"],
                label=e.get("label"),
                condition=e.get("condition"),
                context_mapping=e.get("context_mapping"),
            )
            for e in data.get("edges", ())
        ),
        skills=tuple(
            JourneyAgentSkill(
                id=s["id"],
                name=s["name"],
                description=s["description"],
                tags=tuple(s.get("tags", ())),
            )
            for s in data.get("skills", ())
        ),
        system_prompt=data["system_prompt"],
        source_project=data.get("source_project"),
        created_at=data["created_at"],
    )
