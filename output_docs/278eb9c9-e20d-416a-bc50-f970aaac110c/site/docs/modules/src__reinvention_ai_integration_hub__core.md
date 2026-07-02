# Module — `src/reinvention_ai_integration_hub/core`

_Domain hint: `Agentic AI orchestration and tool integration (LLM agents, MCP tool protocol, agent-to-agent messaging, workflow planning)`_

## Responsibility

This module is the core engine of the AI integration hub, providing the central orchestration, execution, and protocol-handling machinery for agentic AI workflows. It houses the `AgenticOrchestrator` which drives multi-iteration LLM decision loops with tool use and approval gating, an MCP (Model Context Protocol) subsystem (`MCPConnector`, `MCPExecutor`) that bridges LiteLLM proxy with MCP tool servers for discovery and invocation, and an A2A (Agent-to-Agent) client (`A2ACaller`) for JSON-RPC based remote agent communication. It additionally provides planning primitives (`PlanValidator`, `PlanningOrchestrator`/SSE activity emitter, `WorkflowStateMachine`), tool call approval handling (`ToolCallHandler`), and dynamic skill/system-prompt loading (`SkillsLoader`). The module is marked isolated in the dependency graph, meaning no other packaged modules are shown as importing from or being imported by it in the provided graph block, though internally it references sibling packages like `models`, `services.agent_registry_service`, and its own submodules.

## Public surface

- `AgenticOrchestrator`
- `MCPConnector`
- `get_tool_server_map`
- `MCPExecutor`
- `ToolCallHandler`
- `generate_tool_description`
- `A2ACaller`
- `A2ACallerError`
- `A2ACardResolutionError`
- `A2ASkillNotFoundError`
- `A2AJsonRpcError`
- `fetch_agent_card`
- `call_a2a_jsonrpc`
- `build_message_params`
- `build_task_params`
- `PlanValidator`
- `PlanningFailedError`
- `AgentActivityEmitter`
- `build_agent_activity_event`
- `WorkflowStateMachine`
- `InvalidTransitionError`
- `SkillsLoader`
- `get_skill_set`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `get_all_skills_combined`

## Collaborators

- `models.chat_completion`
- `models.tenant_config`
- `models.planning`
- `services.agent_registry_service`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This is the core package initializer that imports and exposes the central components of the AI in… | `agentic_orchestrator`, `mcp_connector`, `mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | This file implements an A2A (Agent-to-Agent) communication client that discovers remote agents vi… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+7) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | This file implements the AgenticOrchestrator class, which manages autonomous agent decision loops… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file provides an HTTP-based connector for integrating LiteLLM proxy with MCP (Model Context… | `MCPConnector`, `get_tool_server_map` |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file implements the MCPExecutor class, which is responsible for executing MCP (Model Context… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | This file provides a PlanValidator class that validates raw plan dictionaries returned by LLMs, c… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file provides orchestration of an agent's planning workflow by emitting structured Server-Se… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file provides a dynamic loader for AI agent skills from a markdown file (skills.md), support… | `SkillsLoader`, `get_skill_set`, `get_skills_loader`, … (+3) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | This file is responsible for handling tool call execution and approval workflows. It manages whic… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | Provides a pure-logic state machine for workflow state transitions. It validates event-driven tra… | `InvalidTransitionError`, `WorkflowStateMachine` |

---

See also: [Modules index](index.md) — every module in this run.
