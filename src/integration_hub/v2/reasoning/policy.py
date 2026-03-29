"""Hub-side reasoning policy application for Anthropic ``/v1/messages`` payloads.

Policy is built dynamically from ``_meta`` on each tool — the hub has no
hardcoded knowledge of frontend tool names.

Gate validation is handled by the ``advance_workflow`` tool itself (a Hub-native
MCP tool), not by conversation scanning. The policy only infers the current
workflow stage for tool/agent filtering.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from .instructions import build_first_prompt_mandate, build_system_instructions, normalize_tool_name
from .registry import ReasoningRegistry, parse_tool_metadata
from .workflow import (
    WorkflowStage,
    can_advance,
    get_return_targets,
    get_stage_config,
    normalize_stage,
)

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class InferredWorkflowState:
    """Workflow state inferred from the payload."""

    stage: WorkflowStage
    first_prompt_mandate: str | None = None


def _tool_result_text(raw_content: object) -> str:
    """Extract normalized text from Anthropic ``tool_result.content``."""
    if isinstance(raw_content, str):
        return raw_content
    if isinstance(raw_content, list):
        parts: list[str] = []
        for item in raw_content:
            if isinstance(item, dict) and item.get("type") == "text":
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "\n".join(parts)
    return ""


def _iter_content_blocks(content: object) -> list[dict[str, object]]:
    """Return dict-like content blocks from an Anthropic message ``content`` field."""
    if isinstance(content, list):
        return [item for item in content if isinstance(item, dict)]
    return []


def _extract_stage(text: str) -> WorkflowStage | None:
    """Parse a workflow stage from structured JSON tool output, if present."""
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(parsed, dict):
        return None
    stage = parsed.get("workflow_stage") or parsed.get("to_stage")
    return normalize_stage(stage) if isinstance(stage, str) else None


def infer_workflow_state(
    messages: list[dict[str, object]],
    *,
    initial_stage: WorkflowStage = "THINKING",
) -> InferredWorkflowState:
    """Infer the current workflow stage from Anthropic ``messages`` history.

    Scans ``tool_result`` content blocks for structured JSON containing a
    ``workflow_stage`` or ``to_stage`` field (emitted by workflow transition
    tools).  The last matching stage wins.

    Args:
        messages: The ``messages`` array from the Anthropic request payload.
        initial_stage: Starting stage before scanning messages.  Canvas sends
            the persisted stage via ``_workflowStage`` so the hub does not
            default to ``THINKING`` on empty histories.

    Returns:
        The inferred workflow state (current stage).
    """
    stage: WorkflowStage = initial_stage

    for message in messages:
        role = message.get("role")
        if role != "user":
            continue

        blocks = _iter_content_blocks(message.get("content"))
        for block in blocks:
            if block.get("type") != "tool_result":
                continue
            text = _tool_result_text(block.get("content")).strip()
            parsed_stage = _extract_stage(text)
            if parsed_stage:
                stage = parsed_stage

    return InferredWorkflowState(stage=stage)


def _get_tool_meta(tool: object) -> dict[str, object] | None:
    """Extract ``_meta`` dict from a tool definition, if present."""
    if isinstance(tool, dict):
        # Accept either `_meta` (frontend convention) or `meta` (gateway/proxy convention).
        meta = tool.get("_meta") if isinstance(tool.get("_meta"), dict) else tool.get("meta")
        if isinstance(meta, dict):
            return meta
    return None


def _filter_tools_for_stage(
    *,
    tools: list[object],
    state: InferredWorkflowState,
    registry: ReasoningRegistry,
) -> list[object]:
    """Return only the tools allowed for the current stage."""
    allowed_known = registry.get_allowed_tools_for_stage(state.stage)
    known_names = {reg.name for reg in registry.registrations}
    mcp_enabled = get_stage_config(state.stage).mcp_enabled

    filtered: list[object] = []
    removed: list[tuple[str, str]] = []
    for tool in tools:
        name = normalize_tool_name(tool)
        if not name:
            filtered.append(tool)
            continue

        if name.startswith("mcp__") and not mcp_enabled:
            removed.append((name, "mcp_disabled"))
            continue

        meta = _get_tool_meta(tool)
        workflow_role = meta.get("workflowRole") if meta else None

        if workflow_role == "advance" and can_advance(state.stage) is None:
            removed.append((name, "advance_not_allowed"))
            continue

        if workflow_role == "return" and not get_return_targets(state.stage):
            removed.append((name, "return_not_allowed"))
            continue

        if name in known_names and name not in allowed_known:
            removed.append((name, "stage_mismatch"))
            continue

        filtered.append(tool)

    kept = sorted(n for n in (normalize_tool_name(t) for t in filtered) if n)
    _log.info(
        "[stage-filter] stage=%s | %d/%d tools kept: %s",
        state.stage,
        len(filtered),
        len(tools),
        kept,
    )
    if removed:
        for name, reason in removed:
            _log.debug("[stage-filter] REMOVED %s — reason: %s", name, reason)

    return filtered


def apply_reasoning_policy(
    payload: dict[str, object],
) -> InferredWorkflowState:
    """Apply hub workflow/tool policy to an Anthropic ``messages`` request payload.

    The registry is built dynamically from ``_meta`` on each tool -- the hub
    has no hardcoded knowledge of frontend tool names, stage assignments,
    or instruction rules.

    Gate validation is handled by the ``advance_workflow`` tool at call time,
    not by filtering it from the tool list.

    Args:
        payload: The mutable JSON body of the Anthropic request.

    Returns:
        The inferred workflow state (used by routing for stage-filtered agent selection).
    """
    raw_stage_hint = payload.pop("_workflowStage", None)
    initial_stage: WorkflowStage = (
        normalize_stage(raw_stage_hint) if isinstance(raw_stage_hint, str) else "THINKING"
    )

    is_first_prompt = bool(payload.pop("_isFirstPrompt", False))
    raw_project_hash = payload.pop("_projectHash", None)
    project_hash = (
        raw_project_hash if isinstance(raw_project_hash, str) and raw_project_hash else None
    )

    raw_messages = payload.get("messages")
    messages: list[dict[str, object]]
    if isinstance(raw_messages, list):
        messages = [item for item in raw_messages if isinstance(item, dict)]
    else:
        messages = []

    raw_tools = payload.get("tools")
    tools = list(raw_tools) if isinstance(raw_tools, list) else []

    registry = parse_tool_metadata(tools)

    inferred = infer_workflow_state(messages, initial_stage=initial_stage)

    filtered_tools = _filter_tools_for_stage(
        tools=tools,
        state=inferred,
        registry=registry,
    )
    payload["tools"] = filtered_tools

    tool_names = {
        name for name in (normalize_tool_name(tool) for tool in filtered_tools) if name is not None
    }
    payload["system"] = build_system_instructions(
        registry=registry,
        stage=inferred.stage,
        tool_names=tool_names,
        existing_system=payload.get("system"),
    )

    mandate = build_first_prompt_mandate(project_hash) if is_first_prompt and project_hash else None

    return InferredWorkflowState(stage=inferred.stage, first_prompt_mandate=mandate)
