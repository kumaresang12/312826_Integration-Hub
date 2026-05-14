"""
Shared Agent Matching Data Structures
======================================

This module provides shared data classes used across agent matching implementations:
- SingleShotAgentMatcher: Single LLM call that directly ranks agents per step
  (see single_shot_agent_matcher.py)

The previous two-stage hybrid matching pipeline (LLM skill inference + A2A formula scoring)
has been deprecated and replaced with single-shot LLM matching that embeds scoring criteria
directly in the prompt.

Note: This module is kept for backward compatibility and shared data structures.
All active agent matching functionality has been migrated to SingleShotAgentMatcher.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def _normalise_text(text: str) -> str:
    """Collapse whitespace and strip control characters."""
    return " ".join(text.replace("\n", " ").split())


@dataclass
class WorkflowStep:
    """Single workflow step entry."""

    phase: str
    phase_description: Optional[str]
    sub_phase: str
    sub_phase_description: Optional[str]
    step_number: str
    name: str
    description: str
    prerequisites: Optional[str]
    depends_on: Optional[List[str]] = None  # List of step IDs this step depends on
    is_parallelizable: bool = False  # True if step has no dependencies

    @classmethod
    def from_dict(cls, payload: Dict[str, str]) -> "WorkflowStep":
        """Construct a workflow step from a raw dictionary."""
        phase = payload.get("Phase") or payload.get("Phase Name") or "Unspecified"
        phase_description = payload.get("PhaseDescription") or payload.get("phase_description")
        sub_phase = payload.get("SubPhase") or payload.get("sub_phase") or ""
        sub_phase_description = payload.get("SubPhaseDescription") or payload.get("sub_phase_description")
        step_number = payload.get("Step No.") or payload.get("Step") or ""
        name = payload.get("Step Name") or payload.get("Step Name\n") or ""
        description = payload.get("Description") or ""
        prerequisites = payload.get("Pre-Requisite") or payload.get("Prerequisite")
        depends_on = (
            payload.get("depends_on")
            or payload.get("Depends On")
            or payload.get("dependsOn")
        )
        is_parallelizable = payload.get("is_parallelizable", False)

        clean_name = _normalise_text(name)
        clean_description = _normalise_text(description)
        clean_prereq = _normalise_text(prerequisites) if prerequisites else None
        clean_phase_description = _normalise_text(phase_description) if phase_description else None
        clean_sub_phase_description = _normalise_text(sub_phase_description) if sub_phase_description else None

        # Convert depends_on to list if it's a string or None
        depends_list = []
        if depends_on:
            if isinstance(depends_on, str):
                depends_list = [s.strip() for s in depends_on.split(",")]
            elif isinstance(depends_on, list):
                depends_list = depends_on

        # Fallback: if depends_on is empty but Pre-Requisite has a value,
        # derive depends_on from it.  Pre-Requisite can be a step ref like
        # "Step: 1" or a comma-separated list.
        if not depends_list and clean_prereq:
            depends_list = [s.strip() for s in clean_prereq.split(",") if s.strip()]

        return cls(
            phase=_normalise_text(phase),
            phase_description=clean_phase_description,
            sub_phase=_normalise_text(sub_phase) if sub_phase else "",
            sub_phase_description=clean_sub_phase_description,
            step_number=_normalise_text(step_number),
            name=clean_name,
            description=clean_description,
            prerequisites=clean_prereq,
            depends_on=depends_list if depends_list else None,
            is_parallelizable=bool(is_parallelizable),
        )


@dataclass
class RankedAgent:
    """Agent with its match score for ranking."""

    agent: Any  # AgentRegistry type
    agent_match: Any  # AgentMatch type
    score: float


@dataclass
class StepAgentMatch:
    """Result of matching a workflow step to an agent."""

    step: WorkflowStep
    agent: Optional[Any]  # Primary matched agent (highest score), AgentRegistry type
    agent_match: Optional[Any]  # Match details for primary agent, AgentMatch type
    ranked_agents: List[RankedAgent] = (
        None  # All agents ranked by score (highest first)
    )
    skills: List[str] = None  # Skills matched/inferred for this step
    justification: str = ""


class HybridAgentMatcherError(Exception):
    """Raised when agent matching encounters an error."""


@dataclass
class HybridAgentMatcherResult:
    """Structured result from agent matching."""

    matches: List[StepAgentMatch]
    raw_llm_response: str
    inferred_skills_map: Dict[str, List[str]]  # step_number -> skills


__all__ = [
    "HybridAgentMatcherError",
    "HybridAgentMatcherResult",
    "WorkflowStep",
    "StepAgentMatch",
    "RankedAgent",
]
