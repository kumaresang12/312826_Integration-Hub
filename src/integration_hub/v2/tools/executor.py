"""Execute Hub-owned backend tools and return serialised results.

Each handler validates its input via pydantic, performs the side effect
(e.g. agent registration on LiteLLM), and returns a human-readable result
string that becomes the ``tool_result`` content.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, cast

import httpx
from pydantic import BaseModel, field_validator

from integration_hub.v2.agents.definitions import AgentCard
from integration_hub.v2.agents.registry import register_agent
from integration_hub.v2.agents.startup import _agent_payload
from integration_hub.v2.journey_agents.compiler import compile_journey
from integration_hub.v2.journey_agents.store import store_artifact
from integration_hub.v2.reasoning.workflow import ALL_WORKFLOW_STAGES_SET, WorkflowStage

if TYPE_CHECKING:
    from integration_hub.v2.memory.repository import MemoryRepository

_JOURNEY_AGENT_STAGES: tuple[WorkflowStage, ...] = ("APPROVED", "COMPLETE")

_log = logging.getLogger(__name__)

_LITELLM_AGENTS_PATH = "/v1/agents"


def _litellm_headers(api_key: str | None) -> dict[str, str]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _agent_post_succeeded(resp: httpx.Response) -> bool:
    if resp.is_success:
        return True
    text = resp.text.lower()
    return bool(
        resp.status_code in (400, 500) and ("unique constraint" in text or "already exists" in text)
    )


async def _post_agent_to_litellm(
    litellm_base: str,
    litellm_api_key: str | None,
    payload: dict[str, object],
) -> tuple[bool, str]:
    """POST an agent to LiteLLM. Returns (ok, error_detail_or_empty)."""
    url = f"{litellm_base.rstrip('/')}{_LITELLM_AGENTS_PATH}"
    headers = _litellm_headers(litellm_api_key)
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        return False, str(exc)

    if _agent_post_succeeded(resp):
        return True, ""
    return False, f"{resp.status_code} {resp.text[:200]}"


class CreateAgentInput(BaseModel):
    """Validated input for the ``create_agent`` tool."""

    agent_name: str
    description: str
    system_prompt: str
    stages: list[str]

    @field_validator("agent_name", "description", "system_prompt")
    @classmethod
    def must_be_non_empty(cls, v: str, info: Any) -> str:
        if not v.strip():
            msg = f"{info.field_name} must be a non-empty string"
            raise ValueError(msg)
        return v

    @field_validator("stages", mode="before")
    @classmethod
    def coerce_stages(cls, v: object) -> object:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                pass
            return [v]
        return v

    @field_validator("stages")
    @classmethod
    def must_be_valid_stages(cls, v: list[str]) -> list[str]:
        if not v:
            msg = "stages must be a non-empty list"
            raise ValueError(msg)
        for s in v:
            if s not in ALL_WORKFLOW_STAGES_SET:
                msg = f"invalid stage '{s}'; must be one of {sorted(ALL_WORKFLOW_STAGES_SET)}"
                raise ValueError(msg)
        return v


class PublishJourneyAgentInput(BaseModel):
    """Validated input for the ``publish_journey_agent`` tool.

    Accepts either explicit ``journey_name``/``nodes``/``edges`` or a single
    ``journey_graph`` JSON string containing ``{"name": ..., "nodes": [...], "edges": [...]}``.
    """

    model_config = {"extra": "ignore"}

    agent_name: str
    description: str
    journey_name: str = ""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    journey_graph: str | dict[str, Any] | None = None
    categories: list[str] | None = None
    source_project: str | None = None

    @field_validator("categories", mode="before")
    @classmethod
    def coerce_categories(cls, v: object) -> object:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                pass
            return [v]
        return v

    @field_validator("agent_name", "description")
    @classmethod
    def must_be_non_empty(cls, v: str, info: Any) -> str:
        if not v.strip():
            msg = f"{info.field_name} must be a non-empty string"
            raise ValueError(msg)
        return v

    def resolve_graph(self) -> None:
        """Populate journey_name/nodes/edges from journey_graph when the explicit fields are empty."""
        if self.nodes and self.journey_name:
            return
        if self.journey_graph is None:
            return
        graph = self.journey_graph
        if isinstance(graph, str):
            graph = json.loads(graph)
        if not isinstance(graph, dict):
            return
        if not self.journey_name:
            self.journey_name = str(graph.get("name", self.agent_name))
        if not self.nodes:
            self.nodes = graph.get("nodes", [])
        if not self.edges:
            self.edges = graph.get("edges", [])


async def _execute_create_agent(
    tool_input: dict[str, object],
    litellm_base: str,
    litellm_api_key: str | None,
) -> str:
    """Create an ``AgentCard``, register it locally and on LiteLLM."""
    _log.info("[create_agent] invoked with input: %s", tool_input)
    try:
        inp = CreateAgentInput.model_validate(tool_input)
    except Exception as exc:
        _log.warning("[create_agent] validation failed: %s", exc)
        return f"Error: {exc}"

    agent_name = inp.agent_name.strip()
    description = inp.description.strip()
    system_prompt = inp.system_prompt.strip()
    validated_stages = cast("list[WorkflowStage]", inp.stages)
    stages = tuple(validated_stages)
    categories: tuple[str, ...] = ()

    agent = AgentCard(
        name=agent_name,
        description=description,
        stages=stages,
        system=system_prompt,
        categories=categories,
        is_routing=False,
    )
    register_agent(agent)

    ok, err = await _post_agent_to_litellm(litellm_base, litellm_api_key, _agent_payload(agent))
    if ok:
        _log.info("Registered dynamic agent '%s' on litellm", agent_name)
    else:
        _log.warning(
            "LiteLLM registration failed for '%s': %s",
            agent_name,
            err,
        )
        return f"Agent '{agent_name}' registered locally but LiteLLM registration failed ({err})."

    result = (
        f"Agent '{agent_name}' created and registered successfully. "
        f"Stages: {', '.join(stages)}. Description: {description}. "
        f"If a journey agent node (type 'agent') corresponds to this agent, "
        f"attach it using the journey mapping tool."
    )
    _log.info("[create_agent] completed: agent='%s' stages=%s", agent_name, stages)
    return result


async def _execute_publish_journey_agent(
    tool_input: dict[str, object],
    litellm_base: str,
    litellm_api_key: str | None,
    memory_repo: MemoryRepository,
) -> str:
    """Compile a journey into an agent, persist it, and register on LiteLLM."""
    _log.info(
        "[publish_journey_agent] invoked: agent_name=%s nodes=%d edges=%d",
        tool_input.get("agent_name"),
        len(tool_input.get("nodes") or []),
        len(tool_input.get("edges") or []),
    )
    try:
        inp = PublishJourneyAgentInput.model_validate(tool_input)
        inp.resolve_graph()
    except Exception as exc:
        _log.warning("[publish_journey_agent] validation failed: %s", exc)
        return f"Error: {exc}"

    agent_name = inp.agent_name.strip()
    description = inp.description.strip()
    journey_name = inp.journey_name.strip() or agent_name
    nodes: list[Any] = inp.nodes
    edges: list[Any] = inp.edges

    if not nodes:
        return "Error: nodes must be a non-empty list (provide nodes/edges or journey_graph)."
    stages = _JOURNEY_AGENT_STAGES

    categories: tuple[str, ...] | None = None
    if inp.categories:
        categories = tuple(inp.categories)

    definition, card = compile_journey(
        agent_name=agent_name,
        description=description,
        journey_name=journey_name,
        nodes=nodes,
        edges=edges,
        stages=stages,
        categories=categories,
        source_project=inp.source_project,
    )

    record_id = await store_artifact(definition, memory_repo)
    if record_id is None:
        return f"Error: failed to persist definition for '{agent_name}' in memory."

    register_agent(card)

    ok, err = await _post_agent_to_litellm(litellm_base, litellm_api_key, _agent_payload(card))
    if ok:
        _log.info("Published journey agent '%s' on litellm", agent_name)
    else:
        _log.warning(
            "LiteLLM registration failed for journey agent '%s': %s",
            agent_name,
            err,
        )
        return (
            f"Journey agent '{agent_name}' compiled and stored but LiteLLM "
            f"registration failed ({err})."
        )

    return (
        f"Journey agent '{agent_name}' published successfully. "
        f"Version: {definition.version}. Skills: {len(definition.skills)}. "
        f"Activities: {len(definition.activities)}. "
        f"Stages: {', '.join(stages)}."
    )


async def execute_backend_tool(
    name: str,
    tool_input: dict[str, object],
    litellm_base: str,
    litellm_api_key: str | None = None,
    memory_repo: MemoryRepository | None = None,
) -> str:
    """Dispatch a Hub-owned backend tool by name and return the result text.

    Args:
        name: Tool identifier (e.g. ``create_agent``).
        tool_input: Validated tool arguments as a JSON-like object dict.
        litellm_base: LiteLLM proxy base URL for agent registration.
        litellm_api_key: Optional ``LITELLM_MASTER_KEY`` for management API auth.
        memory_repo: Required for ``publish_journey_agent`` (artifact persistence).

    Returns:
        Human-readable result or an ``Error: ...`` message string.
    """
    if name == "create_agent":
        return await _execute_create_agent(tool_input, litellm_base, litellm_api_key)
    if name == "publish_journey_agent":
        if memory_repo is None:
            return "Error: memory repository not configured for publish_journey_agent."
        return await _execute_publish_journey_agent(
            tool_input, litellm_base, litellm_api_key, memory_repo
        )
    return f"Error: unknown backend tool '{name}'"
