"""MCP server exposing Hub-owned tools via streamable HTTP.

Canvas auto-discovers these tools at ``${backendUrl}/mcp`` using the
standard MCP tool discovery protocol.  Tool execution flows through
MCP ``callTool`` — no custom API or backend tool loop needed.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from fastmcp import FastMCP

from integration_hub.v2.journey_agents.execution.engine import WorkflowEngine
from integration_hub.v2.journey_agents.execution.store import InMemoryExecutionStore
from integration_hub.v2.journey_agents.store import get_artifact
from integration_hub.v2.litellm.mcp_server import (
    _fetch_agents,
    _fetch_tools,
    _is_hub_gateway_tool,
    _matches,
)
from integration_hub.v2.memory.models import MemoryKind  # noqa: TC001 — FastMCP introspects at runtime
from integration_hub.v2.memory.tools import (
    handle_get_memory,
    handle_get_workflow_stage,
    handle_save_memory,
    handle_save_project,
    handle_search_memory,
)
from integration_hub.v2.skills import (
    AGENT_CREATION_SKILLS,
    EXECUTION_SKILLS,
    JOURNEY_CREATION_SKILLS,
    JOURNEY_PUBLISHING_SKILLS,
    MARKETPLACE_SKILLS,
    MEMORY_SKILLS,
    WORKFLOW_SKILLS,
)

from .executor import _execute_create_agent, _execute_publish_journey_agent
from .workflow_executor import execute_advance_workflow, execute_return_workflow

if TYPE_CHECKING:
    from integration_hub.v2.journey_agents.execution.store import ExecutionStore
    from integration_hub.v2.memory.repository import MemoryRepository

    from .workflow_state import WorkflowStateRepository

_SAVE_MEMORY_INSTRUCTION = (
    "Use save_memory to persist important artifacts. "
    "The kind parameter must be one of: file, summary, conversation, "
    "journey, project, note, agent. "
    "Use 'summary' for plans, architectural decisions, and research findings. "
    "Use 'file' for code snippets and file contents. "
    "Use 'note' for implementation notes and observations. "
    "Calling save_memory with the same title, kind, and project_id updates the existing "
    "memory instead of creating a duplicate — there is no need to save the same artifact "
    "more than once. Always include a descriptive title and appropriate kind."
)

_CREATE_AGENT_INSTRUCTION = (
    "Use create_agent to register a new single-responsibility agent in the marketplace. "
    "MANDATORY SEQUENCE — follow this exactly, no exceptions: "
    "  1. Call list_agents to retrieve ALL agents currently registered in the marketplace. "
    "  2. Review the full list. Only proceed to create_agent if no suitable agent exists. "
    "  3. Before creating ANY agent, determine the COMPLETE list of all agents that need to be "
    "     created. Call save_memory with kind='note' and title='Agent Creation Plan' to persist "
    "     this full list before starting. Do NOT call create_agent until save_memory completes. "
    "  4. Then, and only then, create and map all agents in sequence. "
    "Parameters: agent_name (string), description (string), system_prompt (string), "
    "stages (list of strings, e.g. ['PLAN_READY', 'APPROVED']). "
    "After a successful creation, if the journey contains a corresponding agent node, "
    "attach it using map_journey_agent with: "
    "path (string, journey file path), nodeId (string, node ID), agentId (string, agent name). "
    "NEVER use journey_path, node_id, or agent_name as parameter names for map_journey_agent."
)

_PUBLISH_JOURNEY_AGENT_INSTRUCTION = (
    "Use publish_journey_agent to package the EXISTING completed journey into a reusable "
    "A2A-aligned agent and register it in the marketplace. "
    "Read the existing journey file to get its graph, then publish it as-is. "
    "Do NOT create a new journey or modify the existing one before publishing. "
    "Context threading fields (contextRequirements, contextOutput, contextMapping) are "
    "OPTIONAL — do not block or delay publishing because they are absent. "
    "Pass the full graph to this tool. "
    "The tool accepts these parameters: "
    "  agent_name (string, required) — name for the published agent, "
    "  description (string, required) — description of the agent, "
    "  journey_graph (object or JSON string, optional) — the full journey as {\"name\": ..., \"nodes\": [...], \"edges\": [...]}, "
    "  journey_name (string, optional) — journey name if not using journey_graph, "
    "  nodes (list, optional) — node list if not using journey_graph, "
    "  edges (list, optional) — edge list if not using journey_graph, "
    "  categories (list, optional) — category tags, "
    "  source_project (string, optional) — project ID to scope artifact lookup. "
    "NEVER pass journey_path or stages — they are not valid parameters and will cause errors. "
    "The published agent is automatically assigned to the APPROVED and COMPLETE workflow stages."
)

_RUN_JOURNEY_INSTRUCTION = (
    "Use run_journey_agent to execute a published journey agent. "
    "Parameters: agent_name (string, required) — the name used when publishing via publish_journey_agent; "
    "input_message (string, optional) — describes what to execute; "
    "source_project (string, optional) — project ID to scope artifact lookup. "
    "The agent must be published first. run_journey_agent is a Hub tool always in your tool set — "
    "do NOT look for it in list_marketplace_tools (that only shows external 3rd-party tools)."
)

_AGENT_DISCOVERY_INSTRUCTION = (
    "Use list_agents and search_agents to discover registered agents before mapping "
    "them to journey nodes or creating new ones."
)

_TOOL_DISCOVERY_INSTRUCTION = (
    "Use list_marketplace_tools and search_marketplace_tools to discover EXTERNAL third-party "
    "MCP tools (e.g. web search, image generation) before mapping them to journey step nodes. "
    "These tools do NOT list Hub-owned tools like run_journey_agent, create_agent, "
    "save_memory, etc. — those are always available directly in your tool set."
)


def _register_agent_tools(
    mcp: FastMCP,
    litellm_base: str,
    litellm_api_key: str | None,
    memory_repo: MemoryRepository,
) -> None:
    """Register agent creation and publishing tools on *mcp*."""

    @mcp.tool(
        meta={
            "stages": ["PLAN_READY"],
            "instruction": _CREATE_AGENT_INSTRUCTION,
        },
    )
    async def create_agent(
        agent_name: str,
        description: str,
        system_prompt: str,
        stages: list[str],
    ) -> str:
        """Register a new single-responsibility agent in the marketplace."""
        return await _execute_create_agent(
            {
                "agent_name": agent_name,
                "description": description,
                "system_prompt": system_prompt,
                "stages": stages,
            },
            litellm_base,
            litellm_api_key,
        )

    @mcp.tool(
        meta={
            "stages": ["APPROVED", "COMPLETE"],
            "categories": ["publisher"],
            "requiresApproval": True,
            "instruction": _PUBLISH_JOURNEY_AGENT_INSTRUCTION,
        },
    )
    async def publish_journey_agent(
        agent_name: str,
        description: str,
        journey_name: str = "",
        nodes: list[dict] | None = None,
        edges: list[dict] | None = None,
        journey_graph: str | dict | None = None,
        categories: list[str] | None = None,
        source_project: str | None = None,
    ) -> str:
        """Package a completed journey into a reusable A2A-aligned agent and register it.

        Provide either explicit journey_name/nodes/edges, or a single journey_graph
        (JSON string or dict) containing {"name": ..., "nodes": [...], "edges": [...]}.
        """
        return await _execute_publish_journey_agent(
            {
                "agent_name": agent_name,
                "description": description,
                "journey_name": journey_name,
                "nodes": nodes or [],
                "edges": edges or [],
                "journey_graph": journey_graph,
                "categories": categories,
                "source_project": source_project,
            },
            litellm_base,
            litellm_api_key,
            memory_repo,
        )


def _register_workflow_tools(
    mcp: FastMCP,
    workflow_repo: WorkflowStateRepository,
) -> None:
    """Register workflow transition tools on *mcp*."""

    @mcp.tool(
        meta={
            "stageExempt": True,
            "workflowRole": "advance",
            "requiresApproval": True,
            "instruction": (
                "Call advance_workflow to move to the next stage after completing all "
                "prerequisites. Pass satisfied_gates with gate names (has_plan, has_journey, "
                "is_saved) as appropriate for the current transition. The workflow "
                "progresses: THINKING -> PLAN_READY -> APPROVED -> COMPLETE."
            ),
        },
    )
    async def advance_workflow(
        project_hash: str,
        satisfied_gates: list[str] | None = None,
    ) -> str:
        """Move the workflow forward to the next stage.

        Args:
            project_hash: Deterministic hash identifying the project.
            satisfied_gates: Gate names that are satisfied (e.g. has_plan, has_journey, is_saved).
        """
        return await execute_advance_workflow(project_hash, satisfied_gates or [], workflow_repo)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "workflowRole": "return",
            "requiresApproval": True,
            "instruction": (
                "Call return_workflow to go back to a previous stage when changes are "
                "needed. Without target_stage, returns to the immediate predecessor."
            ),
        },
    )
    async def return_workflow(
        project_hash: str,
        target_stage: str | None = None,
    ) -> str:
        """Move the workflow back to a previous stage.

        Without target_stage, returns to the immediate predecessor.

        Args:
            project_hash: Deterministic hash identifying the project.
            target_stage: Optional specific stage to return to.
        """
        return await execute_return_workflow(project_hash, target_stage, workflow_repo)


def _register_execution_tools(
    mcp: FastMCP,
    litellm_base: str,
    upstream_model: str,
    litellm_api_key: str | None,
    execution_store: ExecutionStore | None,
    memory_repo: MemoryRepository,
) -> None:
    """Register workflow execution tools on *mcp*."""

    @mcp.tool(
        meta={
            "stages": ["APPROVED", "COMPLETE"],
            "categories": ["executor"],
            "instruction": _RUN_JOURNEY_INSTRUCTION,
        },
    )
    async def run_journey_agent(
        agent_name: str,
        input_message: str = "",
        source_project: str | None = None,
    ) -> str:
        """Execute a published journey agent as a background workflow.

        Args:
            agent_name: Name of the published journey agent to run.
            input_message: Optional input describing what should be executed.
            source_project: Optional project ID to scope artifact lookup.
        """
        store = execution_store or InMemoryExecutionStore()

        definition = await get_artifact(agent_name, memory_repo, project_id=source_project)
        if definition is None:
            return (
                f"Error: no published journey agent found with name '{agent_name}'. "
                "Publish the journey first using publish_journey_agent."
            )

        gateway_url = f"{litellm_base.rstrip('/')}/mcp"
        engine = WorkflowEngine(
            gateway_url=gateway_url,
            upstream_model=upstream_model,
            litellm_api_key=litellm_api_key,
            litellm_base=litellm_base,
        )

        execution = await engine.run(
            definition=definition,
            input_message=input_message,
            store=store,
        )

        summary = {
            "execution_id": execution.id,
            "workflow": execution.workflow_name,
            "journey_name": execution.journey_name,
            "status": execution.status.value,
            "status_url": f"/executions/{execution.id}",
            "activities": {
                aid: {
                    "status": a.status.value,
                    "result": a.result[:200] if a.result else None,
                    "error": a.error,
                }
                for aid, a in execution.activities.items()
            },
        }
        return json.dumps(summary, indent=2)

    @mcp.tool(
        meta={
            "stages": ["APPROVED", "COMPLETE"],
            "categories": ["executor"],
        },
    )
    async def get_execution_status(execution_id: str) -> str:
        """Check the status of a workflow execution.

        Args:
            execution_id: The execution ID returned by run_journey_agent.
        """
        if execution_store is None:
            return "Error: execution store not configured."

        execution = await execution_store.get(execution_id)
        if execution is None:
            return f"Error: no execution found with ID '{execution_id}'."

        detail = {
            "execution_id": execution.id,
            "workflow": execution.workflow_name,
            "journey_name": execution.journey_name,
            "status": execution.status.value,
            "started_at": execution.started_at,
            "completed_at": execution.completed_at,
            "error": execution.error,
            "input_message": execution.input_message,
            "context": execution.context,
            "activities": {
                aid: {
                    "status": a.status.value,
                    "result": a.result,
                    "error": a.error,
                    "started_at": a.started_at,
                    "completed_at": a.completed_at,
                }
                for aid, a in execution.activities.items()
            },
        }
        return json.dumps(detail, indent=2)

    @mcp.tool(
        meta={
            "stages": ["APPROVED", "COMPLETE"],
            "categories": ["executor"],
        },
    )
    async def list_executions() -> str:
        """List all workflow executions with summary status."""
        if execution_store is None:
            return "Error: execution store not configured."

        all_execs = await execution_store.list_all()
        summaries = [
            {
                "execution_id": e.id,
                "workflow": e.workflow_name,
                "journey_name": e.journey_name,
                "status": e.status.value,
                "started_at": e.started_at,
                "completed_at": e.completed_at,
            }
            for e in all_execs
        ]
        return json.dumps(summaries, indent=2)


def _register_memory_tools(
    mcp: FastMCP,
    memory_repo: MemoryRepository,
) -> None:
    """Register enterprise memory tools on *mcp*."""

    @mcp.tool(
        meta={
            "stageExempt": True,
            "instruction": _SAVE_MEMORY_INSTRUCTION,
        },
    )
    async def save_memory(
        title: str,
        content: str,
        kind: MemoryKind,
        tags: list[str] | str | None = None,
        project_id: str | None = None,
    ) -> str:
        """Save an artifact to enterprise memory for long-term retrieval.

        Args:
            title: Short descriptive title for the memory.
            content: The full content to store.
            kind: Type of artifact (use 'summary' for plans and decisions, 'note' for observations).
            tags: Optional tags for filtering and discovery.
            project_id: Optional project identifier to scope the memory.
        """
        return await handle_save_memory(memory_repo, title, content, kind, tags, project_id)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "instruction": (
                "After getting the workflow stage, call search_memory with project_id set to the "
                "project hash to retrieve any stored context (plans, summaries, notes, journeys). "
                "Reference retrieved memories in your response so the user knows you have context."
            ),
        },
    )
    async def search_memory(
        query: str,
        kind: MemoryKind | None = None,
        tags: list[str] | None = None,
        project_id: str | None = None,
    ) -> str:
        """Search stored artifacts by query, kind, tags, or project scope.

        Args:
            query: Free-text search query matched against title and content.
            kind: Optional filter by artifact kind.
            tags: Optional filter -- results must have all specified tags.
            project_id: Optional project identifier to scope results to a specific project.
        """
        return await handle_search_memory(memory_repo, query, kind, tags, project_id)

    @mcp.tool(meta={"stageExempt": True})
    async def get_memory(memory_id: str) -> str:
        """Retrieve a specific memory by ID.

        Args:
            memory_id: The UUID of the memory to retrieve.
        """
        return await handle_get_memory(memory_repo, memory_id)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "instruction": (
                "On the first turn, register the project by calling save_project with the "
                "project hash from the system prompt. This should be done before checking "
                "the workflow stage or retrieving context."
            ),
        },
    )
    async def save_project(
        project_hash: str,
        project_name: str | None = None,
    ) -> str:
        """Register or update a project in enterprise memory.

        Args:
            project_hash: Deterministic hash identifying the project (precomputed by the client).
            project_name: Optional human-readable project name.
        """
        return await handle_save_project(memory_repo, project_hash, project_name)

    @mcp.tool(
        meta={
            "stageExempt": True,
            "workflowRole": "getStage",
            "instruction": (
                "After registering the project, call get_workflow_stage to learn the "
                "current workflow stage and available transitions."
            ),
        },
    )
    async def get_workflow_stage(project_hash: str) -> str:
        """Return the current workflow stage and available transitions.

        Args:
            project_hash: Deterministic hash identifying the project.
        """
        return await handle_get_workflow_stage(memory_repo, project_hash)


def _register_discovery_tools(
    mcp: FastMCP,
    litellm_base: str,
    litellm_api_key: str | None,
) -> None:
    """Register marketplace agent/tool discovery tools on *mcp*."""
    auth_header = f"Bearer {litellm_api_key}" if litellm_api_key else None

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _AGENT_DISCOVERY_INSTRUCTION},
    )
    async def list_agents() -> str:
        """List all agents registered on the marketplace."""
        agents = await _fetch_agents(litellm_base, auth_header)
        if not agents:
            return "No agents are currently registered on the marketplace."
        return json.dumps(agents, indent=2)

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _AGENT_DISCOVERY_INSTRUCTION},
    )
    async def search_agents(query: str, stage: str | None = None) -> str:
        """Search registered agents by name or description, optionally filtered by workflow stage.

        Args:
            query: Free-text query matched against agent name and description.
            stage: Optional workflow stage filter (e.g. THINKING, PLAN_READY, APPROVED, COMPLETE).
        """
        agents = await _fetch_agents(litellm_base, auth_header)
        if not agents:
            return (
                f"No agents found matching '{query}'. No agents are registered on the marketplace."
            )

        results = []
        for agent in agents:
            name = str(agent.get("agent_name", agent.get("name", "")))
            card = agent.get("agent_card_params", {})
            desc = str(card.get("description", "")) if isinstance(card, dict) else ""
            metadata = agent.get("metadata", {})
            stages = metadata.get("stages", []) if isinstance(metadata, dict) else []

            if stage and stage.upper() not in [s.upper() for s in stages if isinstance(s, str)]:
                continue
            if not _matches(name, query) and not _matches(desc, query):
                continue
            results.append(agent)

        if not results:
            agent_names = [str(a.get("agent_name", a.get("name", "unknown"))) for a in agents]
            stage_hint = f" for stage '{stage}'" if stage else ""
            return (
                f"No agents found matching '{query}'{stage_hint}. "
                f"Registered agents: {', '.join(agent_names)}"
            )
        return json.dumps(results, indent=2)

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _TOOL_DISCOVERY_INSTRUCTION},
    )
    async def list_marketplace_tools() -> str:
        """List all MCP tools available through the marketplace gateway.

        NOTE: This only returns EXTERNAL third-party tools (e.g. web search, image generation).
        Hub-owned tools (run_journey_agent, create_agent, save_memory, etc.) are always
        available directly in your tool set and are NOT listed here.
        """
        tools = await _fetch_tools(litellm_base, auth_header)
        external = [t for t in tools if not _is_hub_gateway_tool(str(t.get("name", "")))]
        return json.dumps(external, indent=2)

    @mcp.tool(
        meta={"stageExempt": True, "instruction": _TOOL_DISCOVERY_INSTRUCTION},
    )
    async def search_marketplace_tools(query: str) -> str:
        """Search available MCP tools by name or description.

        Args:
            query: Free-text query matched against tool name and description.
        """
        tools = await _fetch_tools(litellm_base, auth_header)
        results = [
            t
            for t in tools
            if not _is_hub_gateway_tool(str(t.get("name", "")))
            and (
                _matches(str(t.get("name", "")), query)
                or _matches(str(t.get("description", "")), query)
            )
        ]
        return json.dumps(results, indent=2)


def create_hub_mcp_server(
    litellm_base: str,
    workflow_repo: WorkflowStateRepository,
    memory_repo: MemoryRepository,
    execution_store: ExecutionStore | None = None,
    upstream_model: str = "",
    litellm_api_key: str | None = None,
) -> FastMCP:
    """Build a ``FastMCP`` server with Hub-owned tools.

    Args:
        litellm_base: LiteLLM proxy base URL (MCP gateway and model calls).
        workflow_repo: Workflow state persistence port.
        memory_repo: Memory repository for journey agent artifacts and workflow state backing.
        execution_store: Execution store for workflow runs.
        upstream_model: Model alias for agent delegation during execution.
        litellm_api_key: ``LITELLM_MASTER_KEY`` for LiteLLM management and gateway auth.

    Returns:
        A configured ``FastMCP`` instance ready to be mounted in the ASGI app.
    """
    mcp = FastMCP("Integration Hub")

    _register_agent_tools(mcp, litellm_base, litellm_api_key, memory_repo)
    _register_workflow_tools(mcp, workflow_repo)
    _register_execution_tools(
        mcp, litellm_base, upstream_model, litellm_api_key, execution_store, memory_repo
    )
    _register_memory_tools(mcp, memory_repo)
    _register_discovery_tools(mcp, litellm_base, litellm_api_key)

    @mcp.resource("skills://hub-tools")
    def get_skills() -> str:
        """Agent skills describing how to use Hub-owned tools."""
        return json.dumps(
            [
                *AGENT_CREATION_SKILLS,
                *JOURNEY_CREATION_SKILLS,
                *WORKFLOW_SKILLS,
                *JOURNEY_PUBLISHING_SKILLS,
                *EXECUTION_SKILLS,
                *MEMORY_SKILLS,
                *MARKETPLACE_SKILLS,
            ]
        )

    return mcp
