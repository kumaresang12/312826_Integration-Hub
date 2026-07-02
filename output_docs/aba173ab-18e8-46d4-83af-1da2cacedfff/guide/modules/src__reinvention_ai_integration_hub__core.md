# Module — `src/reinvention_ai_integration_hub/core`

_Domain hint: `Agentic AI orchestration / LLM tool-use integration hub (MCP + A2A protocols)`_

## Responsibility

Implements the core agentic orchestration engine of the AI integration hub. Runs multi-turn LLM conversation loops (`AgenticOrchestrator`) that discover tools, sanitize messages, and route chat completions through an MCP (Model Context Protocol) backend via `MCPConnector`, execute tool calls through `MCPExecutor` and `ToolCallHandler` (including approval gating), and load prompt/skill content through `SkillsLoader`. Also provides adjacent capabilities for agent-to-agent JSON-RPC calls (`A2ACaller`), plan validation (`PlanValidator`), workflow state transitions (`WorkflowStateMachine`), and SSE-based planning lifecycle events (`AgentActivityEmitter`). The module is currently isolated in the dependency graph (no fan-in/fan-out recorded), but internally its submodules compose together to form the runtime backbone that higher-level API/service layers would consume.

## Public surface

- `AgenticOrchestrator`
- `MCPConnector`
- `get_tool_server_map`
- `MCPExecutor`
- `ToolCallHandler`
- `generate_tool_description`
- `A2ACaller`
- `fetch_agent_card`
- `call_a2a_jsonrpc`
- `build_message_params`
- `build_task_params`
- `A2ACallerError`
- `A2ACardResolutionError`
- `A2ASkillNotFoundError`
- `A2AJsonRpcError`
- `SkillsLoader`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `get_all_skills_combined`
- `PlanValidator`
- `WorkflowStateMachine`
- `InvalidTransitionError`
- `PlanningFailedError`
- `AgentActivityEmitter`
- `build_agent_activity_event`

## Collaborators

- `models.chat_completion`
- `models.tenant_config`
- `models.planning`
- `services.agent_registry_service`
- `helpers.claude_skill_loader`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This file serves as the package initializer for the core module, exposing the main components of… | `agentic_orchestrator`, `mcp_connector`, `mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | Provides a complete A2A (Agent-to-Agent) client implementation for discovering agent cards, build… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+6) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | This file implements the core agentic orchestration loop that manages multi-turn conversations wi… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file implements MCPConnector, an HTTP-based integration layer that connects LiteLLM chat com… | `MCPConnector`, `get_tool_server_map` |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file provides the MCPExecutor class, which executes MCP tool calls via LiteLLM's /mcp-rest/t… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | This file implements validation logic for LLM-generated execution plans. It checks schema complia… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file is responsible for orchestrating the planning workflow in the AI integration hub. It pr… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file is responsible for dynamically loading and managing AI skills from a markdown file (ski… | `SkillsLoader`, `get_skills_loader`, `get_discovery_system_prompt`, … (+2) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | This file is responsible for handling tool calls in the AI integration hub. It manages tool execu… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | Implements a pure-logic state machine for managing workflow state transitions. Validates transiti… | `InvalidTransitionError`, `WorkflowStateMachine` |

---

See also: [Modules index](index.md) — every module in this run.
