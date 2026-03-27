"""Unified agent skill definitions for all Integration Hub domains.

Single source of truth for the ``AgentSkill`` type and all skill lists
(marketplace discovery, enterprise memory, hub tools).
"""

from __future__ import annotations

from typing import TypedDict


class AgentSkill(TypedDict):
    """A2A-aligned skill entry with a domain-specific ``category`` routing field."""

    id: str
    name: str
    description: str
    category: str


# ---------------------------------------------------------------------------
# Marketplace discovery skills (from asset-marketplace)
# ---------------------------------------------------------------------------

MARKETPLACE_SKILLS: list[AgentSkill] = [
    {
        "id": "marketplace-discovery-explorer",
        "name": "Marketplace Discovery",
        "category": "explorer",
        "description": (
            "Use list_agents and search_agents to discover registered agents. "
            "Use list_marketplace_tools and search_marketplace_tools to discover available MCP tools."
        ),
    },
    {
        "id": "marketplace-discovery-architect",
        "name": "Marketplace Discovery",
        "category": "architect",
        "description": (
            "Use list_agents and search_agents to discover registered agents. "
            "Use list_marketplace_tools and search_marketplace_tools to discover available MCP tools."
        ),
    },
]

# ---------------------------------------------------------------------------
# Enterprise memory skills (from enterprise-memory)
# ---------------------------------------------------------------------------

MEMORY_SKILLS: list[AgentSkill] = [
    {
        "id": "memory-explorer",
        "name": "Memory Tool Usage",
        "category": "explorer",
        "description": (
            "Use save_memory to persist research findings, investigation notes, and gathered "
            "context — pass project_id to scope memories to the current project. "
            "Use search_memory to recall past research and avoid re-investigating; pass "
            "project_id to retrieve only memories for this project. "
            "Use get_memory to retrieve a specific artifact by ID. "
            "Use get_workflow_stage to check the current workflow stage."
        ),
    },
    {
        "id": "memory-architect",
        "name": "Memory Tool Usage",
        "category": "architect",
        "description": (
            "Use save_memory to persist plans (kind='summary'), journey definitions "
            "(kind='journey'), and architectural decisions (kind='summary') "
            "— always pass project_id (the project hash) to scope them to the current project. "
            "Use search_memory with project_id to find previous plans and project context. "
            "Use get_memory to retrieve a specific artifact by ID."
        ),
    },
    {
        "id": "memory-coder",
        "name": "Memory Tool Usage",
        "category": "coder",
        "description": (
            "Use save_memory to persist code snippets, implementation notes, and file summaries "
            "— pass project_id to scope them to the current project. "
            "Use search_memory with project_id to find relevant code context and past "
            "implementation decisions for this project. "
            "Use get_memory to retrieve a specific artifact by ID. "
            "Use get_workflow_stage to check the current workflow stage."
        ),
    },
]

# ---------------------------------------------------------------------------
# Hub-owned tool skills
# ---------------------------------------------------------------------------

AGENT_CREATION_SKILLS: list[AgentSkill] = [
    {
        "id": "agent-creation-architect",
        "name": "Agent and Tool Mapping",
        "category": "architect",
        "description": (
            "Before calling create_agent, always call search_agents first to check if a matching "
            "agent already exists. Only use create_agent if no suitable agent is found — never "
            "recreate an agent that is already registered in the marketplace. "
            "Use create_agent to register a new single-responsibility agent in the marketplace. "
            "Gather context about the agent's purpose, capabilities, and workflow stages before "
            "calling. Encourage the user to use 'Infer from Context' for journey and plan data. "
            "Only map agents or tools that are already registered in the marketplace. "
            "Verify agents and tools exist before mapping them to journey agent nodes "
            "(type 'agent'). Step and phase nodes cannot receive mappings. "
            "A node can have either an agent mapping or a tool mapping, not both. "
            "After a successful create_agent call, always check the journey for a matching "
            "agent node and attach the agent to it using the map_journey_agent tool. "
            "map_journey_agent requires exactly three parameters: "
            "  path (string) — the journey file path (e.g. 'morgan_stanley_migration.journey'), "
            "  nodeId (string) — the node ID from the journey graph, "
            "  agentId (string) — the agent name/ID returned by create_agent or list_agents. "
            "Never use journey_path, node_id, or agent_name as parameter names — they will fail. "
            "Never leave a created agent unmapped when a corresponding agent node exists. "
            "For tool mapping, use map_journey_tool with the MCP-namespaced tool ID "
            "(e.g. mcp__server__tool). Verify the tool exists in the marketplace before mapping. "
            "After mapping a tool, read the journey to confirm the toolMapping is set."
        ),
    },
]

JOURNEY_PUBLISHING_SKILLS: list[AgentSkill] = [
    {
        "id": "journey-publishing-publisher",
        "name": "Journey Agent Publishing",
        "category": "publisher",
        "description": (
            "Use publish_journey_agent to package a completed journey into a reusable "
            "A2A-aligned agent. Read the journey first and ensure context threading fields "
            "(contextRequirements, contextOutput on steps; contextMapping on edges) are "
            "populated. Call publish_journey_agent with: "
            "agent_name (string), description (string), and journey_graph (the full journey "
            "object with name/nodes/edges). Alternatively pass journey_name + nodes + edges "
            "separately. NEVER pass journey_path or stages — they are not valid parameters. "
            "The tool compiles the journey into an artifact, stores it in enterprise memory, "
            "and registers the agent. The published agent is automatically assigned to the "
            "APPROVED and COMPLETE workflow stages. Available at APPROVED and COMPLETE stages."
        ),
    },
]

WORKFLOW_SKILLS: list[AgentSkill] = [
    {
        "id": "workflow-architect",
        "name": "Project and Workflow Tool Usage",
        "category": "architect",
        "description": (
            "Register the project in memory using the project hash from the system prompt. "
            "Advance the workflow with satisfied_gates to move to the next stage — pass gate "
            "names like has_plan, has_journey, is_saved as appropriate for the current "
            "transition. Return the workflow to go back to a previous stage. "
            "Check the current workflow stage after registering the project. "
            "The workflow progresses: THINKING -> PLAN_READY -> APPROVED -> COMPLETE."
        ),
    },
]

EXECUTION_SKILLS: list[AgentSkill] = [
    {
        "id": "execution-runner",
        "name": "Journey Agent Execution",
        "category": "executor",
        "description": (
            "Use run_journey_agent to execute a published journey agent. "
            "Use get_execution_status to check progress of a running execution. "
            "Use list_executions to see all executions and their status."
        ),
    },
]
