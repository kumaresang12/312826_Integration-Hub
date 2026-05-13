"""
DAG utility functions for journey execution workflow.

Pure static functions for building, validating, and manipulating the step
dependency graph. Extracted from JourneyExecutionWorkflow for SRP.
"""

import re
from typing import Any


def _extract_step_sort_key(step: dict[str, Any]) -> int:
    """Extract a numeric sort key from a step dict for positional ordering."""
    step_number = step.get("step_number") or step.get("step_id") or ""
    match = re.search(r"(\d+)", str(step_number))
    return int(match.group(1)) if match else 0


def ensure_sequential_deps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Ensure every step depends on the immediately preceding step in plan order.

    Even when a step declares an explicit depends_on (e.g. step 5 depends on
    step 3), the previous step in sequential order (step 4) is always added
    as an implicit dependency. This guarantees that execution never skips
    intermediate steps — e.g. step 5 will wait for step 4 to finish even
    though it also depends on step 3.

    Mutates the step dicts in-place (adds to depends_on) and returns the
    sorted list.
    """
    # Sort steps by their numeric step number to establish canonical order
    sorted_steps = sorted(steps, key=_extract_step_sort_key)

    for i, step in enumerate(sorted_steps):
        if i == 0:
            continue
        prev_step_id = sorted_steps[i - 1].get("step_id", "")
        if not prev_step_id:
            continue
        deps: list[str] = step.get("depends_on") or []
        if prev_step_id not in deps:
            step["depends_on"] = deps + [prev_step_id]

    return sorted_steps


def build_execution_dag(
    steps: list[dict[str, Any]],
) -> dict[str, set[str]]:
    """
    Build an adjacency map: {step_id → set of dep step_ids that must finish first}.

    Only retains deps that are present in the current execution set (so a
    dep that was filtered out by HITL selection is simply ignored rather
    than causing a deadlock or spurious cycle detection).
    """
    present_ids = {s.get("step_id", "") for s in steps}
    dag: dict[str, set[str]] = {}
    for s in steps:
        step_id = s.get("step_id", "")
        raw_deps: list[str] = s.get("depends_on") or []
        dag[step_id] = {d for d in raw_deps if d in present_ids}
    return dag


def detect_dag_cycle(dag: dict[str, set[str]]) -> list[str]:
    """
    Kahn's algorithm (in-degree BFS) to detect cycles in the DAG.

    Returns a list of step_ids that are part of a cycle.
    Returns an empty list when the DAG is acyclic (happy path).
    """
    in_degree: dict[str, int] = dict.fromkeys(dag, 0)
    for node, deps in dag.items():
        for dep in deps:
            if dep in in_degree:
                in_degree[node] = in_degree[node] + 1

    queue = [node for node, deg in in_degree.items() if deg == 0]
    visited = 0

    while queue:
        node = queue.pop(0)
        visited += 1
        for candidate, deps in dag.items():
            if node in deps:
                in_degree[candidate] -= 1
                if in_degree[candidate] == 0:
                    queue.append(candidate)

    if visited < len(dag):
        return [node for node, deg in in_degree.items() if deg > 0]
    return []


def expand_selection_with_deps(
    dag: dict[str, set[str]],
    selected_ids: set[str],
    all_steps: list[dict[str, Any]],
) -> tuple[set[str], list[str]]:
    """
    Transitively expand a set of selected step_ids to include all their
    declared dependencies (recursively).

    Returns:
        (expanded_set, auto_added_list) where auto_added_list contains
        the step_ids that were added beyond the original selection.
    """
    expanded = set(selected_ids)
    frontier = list(selected_ids)
    while frontier:
        node = frontier.pop()
        for dep in dag.get(node, set()):
            if dep not in expanded:
                expanded.add(dep)
                frontier.append(dep)
    auto_added = sorted(expanded - selected_ids)
    return expanded, auto_added
