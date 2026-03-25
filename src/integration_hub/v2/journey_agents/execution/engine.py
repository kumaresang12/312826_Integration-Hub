"""Workflow engine that walks a journey graph and executes activities.

The engine is stateless — all mutable state lives in the
``ExecutionStore``.  Activity dispatch follows three strategies:

1. **Mapped tool**: calls the tool via the litellm MCP gateway
   (same pattern as proxy tools in ``tools/providers.py``).
2. **Mapped agent**: delegates via litellm's ``/v1/messages`` endpoint
   (Anthropic format).
3. **No mapping**: records the step as completed; context passes through.
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict, deque
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from integration_hub.v2.agents.registry import get_agent_by_name
from integration_hub.v2.litellm.service import _resolve_model

from .types import (
    ActivityExecution,
    ExecutionStatus,
    WorkflowExecution,
)

if TYPE_CHECKING:
    from integration_hub.v2.journey_agents.types import ActivityDefinition, WorkflowDefinition

    from .store import ExecutionStore

_log = logging.getLogger(__name__)

_DEFAULT_MAX_TOKENS = 4096
_DELEGATION_TIMEOUT = httpx.Timeout(60.0)
_INPUT_KEY = "input"
_PREVIOUS_RESULT_KEY = "previous_result"

ProgressCallback = Callable[[str], Coroutine[object, object, None]]


class WorkflowEngine:
    """Walks a ``WorkflowDefinition`` graph, executing activities in order.

    Args:
        gateway_url: LiteLLM MCP gateway URL for tool calls.
        upstream_model: Model alias for agent delegation (e.g. ``"default"``).
        litellm_api_key: ``LITELLM_MASTER_KEY`` for litellm auth.
        litellm_base: LiteLLM proxy base URL for LLM calls.
    """

    def __init__(
        self,
        gateway_url: str,
        upstream_model: str,
        litellm_api_key: str | None = None,
        litellm_base: str | None = None,
    ) -> None:
        self._gateway_url = gateway_url
        self._upstream_model = upstream_model
        self._litellm_api_key = litellm_api_key
        self._litellm_base = litellm_base
        self._headers = {"Authorization": f"Bearer {litellm_api_key}"} if litellm_api_key else None

    async def run(
        self,
        definition: WorkflowDefinition,
        input_message: str,
        store: ExecutionStore,
        on_progress: ProgressCallback | None = None,
    ) -> WorkflowExecution:
        """Execute the full workflow graph and return the final state."""
        execution = WorkflowExecution(
            workflow_id=f"{definition.name}-{definition.version}",
            workflow_name=definition.name,
            journey_name=definition.journey_name,
            input_message=input_message,
        )
        if input_message:
            execution.context[_INPUT_KEY] = input_message
        elif definition.description:
            execution.context[_INPUT_KEY] = definition.description
        for activity in definition.activities:
            execution.activities[activity.id] = ActivityExecution(
                activity_id=activity.id,
            )
        await store.create(execution)

        execution.status = ExecutionStatus.RUNNING
        await store.update(execution)

        order = _topological_sort(definition)

        try:
            for activity_def in order:
                act_exec = execution.activities[activity_def.id]
                act_exec.status = ExecutionStatus.RUNNING
                act_exec.started_at = datetime.now(UTC).isoformat()
                await store.update(execution)

                if on_progress:
                    await on_progress(f"Running activity: {activity_def.name} ({activity_def.id})")

                try:
                    result = await self._dispatch_activity(activity_def, execution, definition)
                    act_exec.status = ExecutionStatus.COMPLETED
                    if result is not None:
                        act_exec.result = result
                except Exception as exc:
                    act_exec.status = ExecutionStatus.FAILED
                    act_exec.error = str(exc)
                    _log.exception(
                        "Activity '%s' failed in workflow '%s'",
                        activity_def.id,
                        execution.id,
                    )
                    raise

                act_exec.completed_at = datetime.now(UTC).isoformat()

                if result is not None:
                    output_key = activity_def.context_output or activity_def.id
                    execution.context[output_key] = result
                    execution.context[_PREVIOUS_RESULT_KEY] = result

                _thread_context(definition, activity_def.id, result, execution.context)
                await store.update(execution)

            execution.status = ExecutionStatus.COMPLETED
        except Exception as exc:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(exc)
        finally:
            execution.completed_at = datetime.now(UTC).isoformat()
            await store.update(execution)

        return execution

    async def _dispatch_activity(
        self,
        activity_def: ActivityDefinition,
        execution: WorkflowExecution,
        _definition: WorkflowDefinition,
    ) -> str | None:
        """Route an activity to the appropriate executor.

        Returns ``None`` for unmapped activities (no tool, no agent).
        """
        activity_context = _build_activity_context(activity_def, execution.context)

        if activity_def.mapped_tool:
            return await self._execute_tool(activity_def.mapped_tool, activity_context)

        if activity_def.mapped_agent:
            return await self._delegate_to_agent(
                activity_def.mapped_agent,
                activity_context,
                activity_def.description or activity_def.name,
            )

        return None

    async def _execute_tool(
        self,
        tool_name: str,
        context: dict[str, str],
    ) -> str:
        """Call a mapped tool via the marketplace MCP gateway."""
        _log.info("Executing tool '%s' via MCP gateway", tool_name)
        try:
            async with (
                streamablehttp_client(self._gateway_url, headers=self._headers) as (
                    read_stream,
                    write_stream,
                    _,
                ),
                ClientSession(read_stream, write_stream) as session,
            ):
                await session.initialize()
                result = await session.call_tool(tool_name, context)
                return _extract_text(result)
        except Exception as exc:
            _log.error("Tool '%s' execution failed: %s", tool_name, exc)
            raise RuntimeError(f"Tool execution failed for {tool_name}: {exc}") from exc

    async def _delegate_to_agent(
        self,
        agent_name: str,
        context: dict[str, str],
        task_description: str,
    ) -> str:
        """Delegate work to a mapped agent via the cloud LiteLLM proxy."""
        _log.info("Delegating to agent '%s'", agent_name)
        agent = get_agent_by_name(agent_name)
        system_prompt = agent.system if agent else f"You are {agent_name}."
        user_content = _build_user_prompt(task_description, context)

        model = _resolve_model(self._upstream_model)
        url = f"{self._litellm_base.rstrip('/')}/v1/messages" if self._litellm_base else ""
        if not url:
            raise RuntimeError("litellm_base not configured for agent delegation")

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._litellm_api_key:
            headers["Authorization"] = f"Bearer {self._litellm_api_key}"
            headers["x-api-key"] = self._litellm_api_key

        body = {
            "model": model,
            "max_tokens": _DEFAULT_MAX_TOKENS,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_content}],
        }

        try:
            async with httpx.AsyncClient(timeout=_DELEGATION_TIMEOUT) as client:
                resp = await client.post(url, json=body, headers=headers)
                resp.raise_for_status()
                data = resp.json()
            return _extract_anthropic_text(data)
        except Exception as exc:
            _log.error("Agent delegation to '%s' failed: %s", agent_name, exc)
            raise RuntimeError(f"Agent delegation failed for {agent_name}: {exc}") from exc


def _build_user_prompt(task_description: str, context: dict[str, str]) -> str:
    """Assemble a clear user prompt from task description and accumulated context."""
    parts: list[str] = [f"## Task\n{task_description}"]

    user_input = context.get(_INPUT_KEY)
    if user_input:
        parts.append(f"## User Input\n{user_input}")

    previous = context.get(_PREVIOUS_RESULT_KEY)
    if previous:
        parts.append(f"## Previous Step Output\n{previous}")

    extra = {k: v for k, v in context.items() if k not in {_INPUT_KEY, _PREVIOUS_RESULT_KEY}}
    if extra:
        parts.append(f"## Additional Context\n{json.dumps(extra, indent=2)}")

    return "\n\n".join(parts)


def _topological_sort(definition: WorkflowDefinition) -> list[ActivityDefinition]:
    """Return activities in dependency order (Kahn's algorithm).

    Falls back to the original activity order when the graph has no
    edges or when a cycle is detected.
    """
    activities_by_id = {a.id: a for a in definition.activities}
    if not definition.edges:
        return list(definition.activities)

    in_degree: dict[str, int] = defaultdict(int)
    adjacency: dict[str, list[str]] = defaultdict(list)

    for a in definition.activities:
        in_degree.setdefault(a.id, 0)

    for edge in definition.edges:
        if edge.source in activities_by_id and edge.target in activities_by_id:
            adjacency[edge.source].append(edge.target)
            in_degree[edge.target] = in_degree.get(edge.target, 0) + 1

    queue: deque[str] = deque(sorted(aid for aid in in_degree if in_degree[aid] == 0))
    ordered: list[str] = []

    while queue:
        node = queue.popleft()
        ordered.append(node)
        for neighbour in sorted(adjacency.get(node, [])):
            in_degree[neighbour] -= 1
            if in_degree[neighbour] == 0:
                queue.append(neighbour)

    if len(ordered) != len(activities_by_id):
        _log.warning("Cycle detected in workflow graph; using original order")
        return list(definition.activities)

    return [activities_by_id[aid] for aid in ordered]


def _build_activity_context(
    activity: ActivityDefinition,
    accumulated: dict[str, str],
) -> dict[str, str]:
    """Extract the subset of accumulated context that this activity requires."""
    if not activity.context_requirements:
        return dict(accumulated)

    return {key: accumulated[key] for key in activity.context_requirements if key in accumulated}


def _thread_context(
    definition: WorkflowDefinition,
    source_id: str,
    result: str | None,
    context: dict[str, str],
) -> None:
    """Apply edge-level context mappings from *source_id* outward.

    When an edge carries a ``context_mapping`` key, the source
    activity's result is copied into the accumulated context under
    that key so downstream activities can reference it by name.
    """
    if result is None:
        return
    for edge in definition.edges:
        if edge.source == source_id and edge.context_mapping:
            context[edge.context_mapping] = result


def _extract_anthropic_text(data: dict[str, object]) -> str:
    """Pull text from an Anthropic-format response dict."""
    content = data.get("content")
    if not isinstance(content, list) or not content:
        return ""
    parts: list[str] = []
    for block in content:
        if isinstance(block, dict):
            if block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        elif hasattr(block, "type") and getattr(block, "type", None) == "text":
            parts.append(str(getattr(block, "text", "")))
    return "\n".join(parts)


def _extract_text(result: object) -> str:
    """Pull text content from an MCP ``CallToolResult``."""
    if not hasattr(result, "content"):
        return str(result)
    parts: list[str] = []
    for block in result.content:
        if hasattr(block, "text"):
            parts.append(block.text)
        elif isinstance(block, dict) and "text" in block:
            parts.append(str(block["text"]))
        else:
            parts.append(str(block))
    return "\n".join(parts)
