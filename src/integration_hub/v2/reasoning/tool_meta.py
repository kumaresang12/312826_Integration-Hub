"""Canonical ``_meta`` model and ingress validation.

Every tool arriving in the Anthropic payload may carry a ``_meta`` dict that
controls stage filtering, category-based agent routing, workflow roles, and
per-tool instructions.  This module defines the typed shape and validates
incoming dicts at the Hub boundary so malformed metadata is caught early.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from integration_hub.v2.agents.definitions import get_all_categories

from .workflow import ALL_WORKFLOW_STAGES, ALL_WORKFLOW_STAGES_SET, WorkflowStage

_log = logging.getLogger(__name__)

_KNOWN_KEYS: frozenset[str] = frozenset(
    {
        "stages",
        "stageExempt",
        "categories",
        "workflowRole",
        "gate",
        "removeWhenGateSatisfied",
        "instruction",
        "requiresApproval",
    }
)

_WORKFLOW_ROLES: frozenset[str] = frozenset({"advance", "return", "getStage"})

WorkflowRole = Literal["advance", "return", "getStage"]


@dataclass(frozen=True)
class ToolGate:
    """Gate signal attached to a tool."""

    satisfies: str
    markers: tuple[str, ...]


@dataclass(frozen=True)
class ToolMeta:
    """Validated per-tool metadata consumed by hub reasoning policy."""

    stages: tuple[WorkflowStage, ...] | None = None
    stage_exempt: bool = False
    categories: tuple[str, ...] | None = None
    workflow_role: WorkflowRole | None = None
    gate: ToolGate | None = None
    remove_when_gate_satisfied: str | None = None
    instruction: str | None = None


WILDCARD_STAGE = "*"


def _parse_stages(raw: object) -> tuple[WorkflowStage, ...] | None:
    if not isinstance(raw, list):
        if raw is not None:
            _log.warning("_meta.stages: expected list, got %s", type(raw).__name__)
        return None
    if WILDCARD_STAGE in raw:
        return ALL_WORKFLOW_STAGES
    valid: list[WorkflowStage] = []
    for item in raw:
        if isinstance(item, str) and item in ALL_WORKFLOW_STAGES_SET:
            valid.append(item)  # type: ignore[arg-type]
        else:
            _log.warning("_meta.stages: ignoring unrecognized value %r", item)
    return tuple(valid) if valid else None


def _parse_gate(raw: object) -> ToolGate | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        _log.warning("_meta.gate: expected object, got %s", type(raw).__name__)
        return None
    satisfies = raw.get("satisfies")
    if not isinstance(satisfies, str) or not satisfies:
        _log.warning("_meta.gate.satisfies: expected non-empty string")
        return None
    raw_markers = raw.get("markers")
    markers: tuple[str, ...] = ()
    if isinstance(raw_markers, list):
        markers = tuple(m for m in raw_markers if isinstance(m, str))
    return ToolGate(satisfies=satisfies, markers=markers)


def parse_meta(raw: object) -> ToolMeta | None:  # noqa: PLR0912
    """Validate a raw ``_meta`` dict into a typed :class:`ToolMeta`.

    Returns ``None`` when *raw* is not a dict.  Logs warnings for
    unrecognized keys or fields with unexpected types so producers get
    actionable feedback.
    """
    if not isinstance(raw, dict):
        return None

    unknown = set(raw.keys()) - _KNOWN_KEYS
    if unknown:
        _log.warning("_meta: unrecognized keys %s", sorted(unknown))

    stage_exempt = bool(raw.get("stageExempt", False))
    stages = _parse_stages(raw.get("stages"))

    raw_categories = raw.get("categories")
    categories: tuple[str, ...] | None = None
    if isinstance(raw_categories, list):
        valid_cats = get_all_categories()
        parsed: list[str] = []
        for item in raw_categories:
            if not isinstance(item, str):
                continue
            if item not in valid_cats:
                _log.warning("_meta.categories: unrecognized category %r", item)
            parsed.append(item)
        categories = tuple(parsed) if parsed else None
    elif raw_categories is not None:
        _log.warning("_meta.categories: expected list, got %s", type(raw_categories).__name__)

    raw_role = raw.get("workflowRole")
    workflow_role: WorkflowRole | None = None
    if isinstance(raw_role, str) and raw_role in _WORKFLOW_ROLES:
        workflow_role = raw_role  # type: ignore[assignment]
    elif raw_role is not None:
        _log.warning("_meta.workflowRole: unrecognized value %r", raw_role)

    gate = _parse_gate(raw.get("gate"))

    raw_rwgs = raw.get("removeWhenGateSatisfied")
    remove_when_gate_satisfied: str | None = None
    if isinstance(raw_rwgs, str) and raw_rwgs:
        remove_when_gate_satisfied = raw_rwgs
    elif raw_rwgs is not None:
        _log.warning(
            "_meta.removeWhenGateSatisfied: expected string, got %s",
            type(raw_rwgs).__name__,
        )

    raw_instruction = raw.get("instruction")
    instruction: str | None = None
    if isinstance(raw_instruction, str) and raw_instruction.strip():
        instruction = raw_instruction.strip()
    elif raw_instruction is not None and not isinstance(raw_instruction, str):
        _log.warning(
            "_meta.instruction: expected string, got %s",
            type(raw_instruction).__name__,
        )

    return ToolMeta(
        stages=stages,
        stage_exempt=stage_exempt,
        categories=categories,
        workflow_role=workflow_role,
        gate=gate,
        remove_when_gate_satisfied=remove_when_gate_satisfied,
        instruction=instruction,
    )
