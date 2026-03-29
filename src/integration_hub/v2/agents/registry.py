"""Mutable in-memory agent registry.

Initialised from the static agent cards at import time. Runtime agents
(created via the ``create_agent`` backend tool) are appended through
:func:`register_agent` and become immediately available for routing.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .definitions import ALL_AGENTS, AgentCard

if TYPE_CHECKING:
    from integration_hub.v2.reasoning.workflow import WorkflowStage

_registry: list[AgentCard] = list(ALL_AGENTS)


def register_agent(agent: AgentCard) -> None:
    """Append *agent* to the live registry (idempotent by name)."""
    for existing in _registry:
        if existing.name == agent.name:
            return
    _registry.append(agent)


def get_all_agents() -> list[AgentCard]:
    """Return every registered agent card."""
    return list(_registry)


def get_agents_for_stage(stage: WorkflowStage) -> list[dict[str, object]]:
    """Return routing-persona dicts whose declared stages include *stage*.

    Only agents with ``is_routing=True`` are considered — journey agents
    created via ``create_agent`` are excluded from the routing pool.
    """
    return [_to_dict(a) for a in _registry if a.is_routing and stage in a.stages]


def get_agent_by_name(name: str) -> AgentCard | None:
    """Look up an agent card by its unique name, or ``None`` if not found."""
    for agent in _registry:
        if agent.name == name:
            return agent
    return None


def _to_dict(agent: AgentCard) -> dict[str, object]:
    """Convert an ``AgentCard`` to the dict format used by the router."""
    return {
        "name": agent.name,
        "description": agent.description,
        "stages": list(agent.stages),
        "system": agent.system,
        "categories": list(agent.categories),
    }


def all_agents_as_dicts() -> list[dict[str, object]]:
    """Return every agent card as a routing-compatible dict."""
    return [_to_dict(a) for a in _registry]


def _reset_registry() -> None:
    """Reset the registry to the static defaults (testing only)."""
    _registry.clear()
    _registry.extend(ALL_AGENTS)
