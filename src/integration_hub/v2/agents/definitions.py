"""Agent cards — A2A-aligned agent identity with workflow extensions.

Naming follows the `A2A protocol <https://a2a-protocol.org/dev/specification/>`_
where applicable (``AgentCard``, ``AgentSkill``).  Fields that have no A2A
counterpart (``stages``, ``system``) are domain-specific extensions for
workflow-stage filtering and system-prompt injection.

Tool-usage skills are registered by providers (Canvas, enterprise-memory, etc.)
via ``POST /providers/register`` and merged into the agent's system prompt at
routing time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from integration_hub.v2.reasoning.workflow import WorkflowStage

_EXPLORER_SYSTEM = (
    "You are an exploration agent. Your job is to research, investigate, and gather information "
    "about the user's problem space before any design or implementation work begins."
)

_ARCHITECT_SYSTEM = (
    "You are an architecture agent. Your job is to design plans and structure the project. "
    "In THINKING stage, focus on creating plans. In PLAN_READY stage, create journey "
    "workflows and prepare the project for implementation."
)

_CODER_SYSTEM = (
    "You are a coding agent. Your job is to write, edit, and manage source code "
    "and project files based on the approved plan."
)

_DEBUGGER_SYSTEM = (
    "You are a debugging agent. Your job is to investigate and fix bugs, "
    "errors, and unexpected behavior in the codebase."
)

_PUBLISHER_SYSTEM = (
    "You are a publishing agent. Your job is to package completed journeys into reusable "
    "A2A-aligned agents and register them in the marketplace."
)

_EXECUTOR_SYSTEM = (
    "You are an execution agent. Your job is to run published journey agents, "
    "track their progress, and report execution results."
)


@dataclass(frozen=True)
class AgentCard:
    """A2A-aligned agent card with workflow extensions.

    Core fields (``name``, ``description``) match the A2A ``AgentCard`` spec.
    ``stages``, ``system``, and ``categories`` are domain extensions for
    workflow filtering, system-prompt injection, and category-based routing.

    ``is_routing`` separates the two agent populations:
    - ``True``  (default) — static personas (EXPLORER, ARCHITECT, …) used only
      by the hub router to inject a system prompt and filter tools per stage.
    - ``False`` — journey agents created via ``create_agent`` or recovered from
      LiteLLM; callable by the execution engine but never used for routing.
    """

    name: str
    description: str
    stages: tuple[WorkflowStage, ...]
    system: str
    categories: tuple[str, ...]
    is_routing: bool = True


EXPLORER = AgentCard(
    name="explorer",
    description="Researches, investigates, and gathers information to understand the problem space.",
    stages=("THINKING",),
    system=_EXPLORER_SYSTEM,
    categories=("explorer",),
)

ARCHITECT = AgentCard(
    name="architect",
    description="Designs plans, creates journeys, and structures the project architecture.",
    stages=("THINKING", "PLAN_READY"),
    system=_ARCHITECT_SYSTEM,
    categories=("architect",),
)

CODER = AgentCard(
    name="coder",
    description="Writes, edits, and manages source code and project files.",
    stages=("APPROVED",),
    system=_CODER_SYSTEM,
    categories=("coder",),
)

DEBUGGER = AgentCard(
    name="debugger",
    description="Investigates and fixes bugs, errors, and unexpected behavior.",
    stages=("APPROVED",),
    system=_DEBUGGER_SYSTEM,
    categories=("debugger",),
)

PUBLISHER = AgentCard(
    name="publisher",
    description="Packages completed journeys into reusable A2A-aligned agents and registers them in the marketplace.",
    stages=("APPROVED", "COMPLETE"),
    system=_PUBLISHER_SYSTEM,
    categories=("publisher",),
)

EXECUTOR = AgentCard(
    name="executor",
    description="Runs published journey agents and tracks execution progress.",
    stages=("APPROVED", "COMPLETE"),
    system=_EXECUTOR_SYSTEM,
    categories=("executor",),
)

ALL_AGENTS: tuple[AgentCard, ...] = (EXPLORER, ARCHITECT, CODER, DEBUGGER, PUBLISHER, EXECUTOR)


def get_all_categories() -> frozenset[str]:
    """Derive the set of valid agent categories from all registered agents."""
    return frozenset(cat for a in ALL_AGENTS for cat in a.categories)
