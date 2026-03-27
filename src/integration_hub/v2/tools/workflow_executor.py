"""Workflow transition logic backed by a WorkflowStateRepository.

Validates stage transitions and gate satisfaction using the Hub's own
workflow graph, then persists the new stage via the injected repository.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from integration_hub.v2.reasoning.workflow import (
    GATE_GUIDANCE,
    can_advance,
    gates_for_next_stage,
    get_return_targets,
    normalize_stage,
)

if TYPE_CHECKING:
    from .workflow_state import WorkflowStateRepository

_log = logging.getLogger(__name__)

_PROJECT_NOT_FOUND = "Error: no project found with hash '{}'. Call save_project first."


def _coerce_gates(gates: list[str] | str | None) -> list[str]:
    if gates is None:
        return []
    if isinstance(gates, str):
        try:
            parsed = json.loads(gates)
            if isinstance(parsed, list):
                return [str(g) for g in parsed]
        except Exception:
            pass
        return [gates]
    return list(gates)


async def execute_advance_workflow(
    project_hash: str,
    satisfied_gates: list[str] | str | None,
    repo: WorkflowStateRepository,
) -> str:
    """Advance the workflow to the next stage after validating gates.

    Args:
        project_hash: Deterministic hash identifying the project.
        satisfied_gates: Gate names the caller asserts are satisfied.
        repo: Workflow state persistence port.

    Returns:
        A result message string (success or error).
    """
    satisfied_gates = _coerce_gates(satisfied_gates)
    current = await repo.get_stage(project_hash)
    if current is None:
        return _PROJECT_NOT_FOUND.format(project_hash)

    next_stg = can_advance(current)
    if next_stg is None:
        return f"Error: Cannot advance from {current} — already at the final stage."

    required_gates = gates_for_next_stage(current)
    missing = [g for g in required_gates if g not in satisfied_gates]
    if missing:
        lines = [f"Error: Cannot advance to {next_stg}. Unsatisfied prerequisites:"]
        for gate in missing:
            guidance = GATE_GUIDANCE.get(gate, "")
            suffix = f" — {guidance}" if guidance else ""
            lines.append(f"  - {gate}{suffix}")
        return "\n".join(lines)

    await repo.save_stage(project_hash, next_stg)
    return json.dumps({"action": "advanced", "from_stage": current, "to_stage": next_stg})


async def execute_return_workflow(
    project_hash: str,
    target_stage: str | None,
    repo: WorkflowStateRepository,
) -> str:
    """Return the workflow to a previous stage.

    Args:
        project_hash: Deterministic hash identifying the project.
        target_stage: Explicit target stage, or ``None`` for the immediate predecessor.
        repo: Workflow state persistence port.

    Returns:
        A result message string (success or error).
    """
    current = await repo.get_stage(project_hash)
    if current is None:
        return _PROJECT_NOT_FOUND.format(project_hash)

    targets = get_return_targets(current)
    if not targets:
        return f"Error: Cannot return from {current} — already at the first stage."

    if target_stage is None:
        resolved = targets[0]
    else:
        normalised = normalize_stage(target_stage)
        if normalised not in targets:
            return (
                f"Error: Cannot return from {current} to {target_stage}. "
                f"Valid targets: {', '.join(targets)}."
            )
        resolved = normalised

    await repo.save_stage(project_hash, resolved)
    return json.dumps({"action": "returned", "from_stage": current, "to_stage": resolved})
