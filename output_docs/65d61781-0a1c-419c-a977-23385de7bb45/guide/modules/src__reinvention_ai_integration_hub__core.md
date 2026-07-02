# Module — `src/reinvention_ai_integration_hub/core`

_Domain hint: `AI agent orchestration and integration platform (LLM tool-calling, MCP/A2A protocol integration)`_

## Responsibility

Provides the core orchestration and execution layer for the Reinvention AI Integration Hub, encompassing agentic conversation loops with LLM tool calling, MCP (Model Context Protocol) tool discovery and execution, Agent-to-Agent (A2A) protocol communication, planning workflows with validation and state machines, and dynamic skill/prompt loading. It coordinates multi-turn LLM interactions, handles tool approval flows, sanitizes messages, routes tool calls to MCP servers with tenant-based filtering, and emits SSE events for real-time planning lifecycle updates.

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
- `SkillsLoader`
- `get_skill_set`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `get_all_skills_combined`
- `WorkflowStateMachine`
- `InvalidTransitionError`

## Collaborators

- `reinvention_ai_integration_hub.models.chat_completion`
- `reinvention_ai_integration_hub.models.tenant_config`
- `reinvention_ai_integration_hub.models.planning`
- `reinvention_ai_integration_hub.services.agent_registry_service`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This is a package initialization file that consolidates and exports the core components of the Re… | `agentic_orchestrator`, `mcp_connector`, `mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | This file provides a high-level client for making Agent-to-Agent (A2A) protocol calls, including… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+7) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | Implements the core agentic orchestration loop that manages multi-turn conversations with LLM too… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file implements the MCPConnector class, which integrates MCP (Model Context Protocol) tools… | `MCPConnector`, `get_tool_server_map` |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file implements the MCPExecutor class, which is responsible for executing MCP (Model Context… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | This file provides validation logic for AI-generated execution plans, performing schema validatio… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file provides orchestration utilities for agent planning workflows, including SSE event emis… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file provides a dynamic skills loader system that parses markdown files containing AI prompt… | `SkillsLoader`, `get_skill_set`, `get_skills_loader`, … (+3) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | This file handles tool call approval workflows, execution via MCP, and building decision response… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | Implements a pure-logic state machine for managing workflow state transitions. Validates transiti… | `InvalidTransitionError`, `WorkflowStateMachine` |

---

See also: [Modules index](index.md) — every module in this run.
