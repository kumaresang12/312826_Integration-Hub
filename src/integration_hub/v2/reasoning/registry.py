"""Dynamic tool registration from frontend-provided ``_meta`` metadata."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .workflow import ALL_WORKFLOW_STAGES, ALL_WORKFLOW_STAGES_SET

if TYPE_CHECKING:
    from collections.abc import Callable

    from .workflow import WorkflowStage


@dataclass(frozen=True)
class ToolRegistration:
    """Tool to stage assignment metadata."""

    name: str
    stages: tuple[WorkflowStage, ...] | None = None
    stage_exempt: bool = False


@dataclass(frozen=True)
class InstructionContext:
    """Runtime context passed to instruction rules."""

    tool_names: frozenset[str]


@dataclass(frozen=True)
class InstructionRule:
    """Conditional instruction rule."""

    when: Callable[[InstructionContext], bool]
    render: Callable[[InstructionContext], str]


@dataclass(frozen=True)
class ReasoningRegistry:
    """Container for registrations and instruction rules built from tool metadata."""

    registrations: tuple[ToolRegistration, ...]
    instruction_rules: tuple[InstructionRule, ...]

    def get_allowed_tools_for_stage(self, stage: WorkflowStage) -> set[str]:
        """Return tool names explicitly allowed for ``stage``."""
        allowed: set[str] = set()
        for reg in self.registrations:
            if reg.stage_exempt or (reg.stages and stage in reg.stages):
                allowed.add(reg.name)
        return allowed

    def render_instructions(self, tool_names: set[str]) -> list[str]:
        """Render instruction rule bodies that match the current tool set."""
        context = InstructionContext(tool_names=frozenset(tool_names))
        rendered: list[str] = []
        for rule in self.instruction_rules:
            if rule.when(context):
                rendered.append(rule.render(context))
        return rendered


WILDCARD_STAGE = "*"


def _normalize_stages(raw: object) -> tuple[WorkflowStage, ...] | None:
    """Convert a JSON list of stage strings into a validated tuple.

    The wildcard ``"*"`` expands to all known stages.
    """
    if not isinstance(raw, list):
        return None
    if WILDCARD_STAGE in raw:
        return ALL_WORKFLOW_STAGES
    valid: list[WorkflowStage] = []
    for item in raw:
        if isinstance(item, str) and item in ALL_WORKFLOW_STAGES_SET:
            valid.append(item)  # type: ignore[arg-type]
    return tuple(valid) if valid else None


def _make_instruction_rule(tool_name: str, text: str) -> InstructionRule:
    """Create an instruction rule that fires when ``tool_name`` is present."""

    def _when(ctx: InstructionContext, _n: str = tool_name) -> bool:
        return _n in ctx.tool_names

    def _render(_ctx: InstructionContext, _t: str = text) -> str:
        return _t

    return InstructionRule(when=_when, render=_render)


def parse_tool_metadata(tools: list[object]) -> ReasoningRegistry:
    """Build a ``ReasoningRegistry`` dynamically from ``_meta`` on each tool.

    Tools without ``_meta`` are treated as unknown: allowed in all stages,
    no instructions.
    """
    registrations: list[ToolRegistration] = []
    instruction_rules: list[InstructionRule] = []

    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name")
        if not isinstance(name, str) or not name:
            continue

        # Accept either `_meta` (frontend) or `meta` (gateway/proxy) keys.
        meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else tool.get("meta")
        if not isinstance(meta, dict):
            continue

        stage_exempt = bool(meta.get("stageExempt", False))
        stages = _normalize_stages(meta.get("stages"))
        registrations.append(ToolRegistration(name=name, stages=stages, stage_exempt=stage_exempt))

        instruction = meta.get("instruction")
        if isinstance(instruction, str) and instruction.strip():
            instruction_rules.append(_make_instruction_rule(name, instruction.strip()))

    return ReasoningRegistry(
        registrations=tuple(registrations),
        instruction_rules=tuple(instruction_rules),
    )
