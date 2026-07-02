# Module — `src/reinvention_ai_integration_hub/core` (LLD)

The `src/reinvention_ai_integration_hub/core` module serves as the orchestration and execution nerve center for the platform's AI agent capabilities, exposing 27 public symbols including `AgenticOrchestrator`, `MCPConnector`, `MCPExecutor`, and `ToolCallHandler`. It coordinates multi-turn LLM conversations with tool-calling loops, routes function invocations to MCP (Model Context Protocol) servers with tenant-aware filtering, and manages Agent-to-Agent protocol exchanges through `A2ACaller` and associated error types. The module's planning subsystem drives validation workflows and emits SSE lifecycle events, while dynamic skill and prompt loading support runtime extensibility. With zero fan-in and fan-out, this module appears architecturally isolated from other first-class modules in the system, though it draws on four collaborators within the `models` and `services` namespaces—`reinvention_ai_integration_hub.models.chat_completion`, `reinvention_ai_integration_hub.models.tenant_config`, `reinvention_ai_integration_hub.models.planning`, and `reinvention_ai_integration_hub.services.agent_registry_service`—to access data contracts and registry lookups.

The public surface spans orchestration primitives (`AgenticOrchestrator`), connector abstractions (`MCPConnector`, `get_tool_server_map`), execution engines (`MCPExecutor`), tool introspection helpers (`generate_tool_description`), and A2A protocol machinery (`A2ACaller`, `fetch_agent_card`, plus error specializations like `A2ACardResolutionError` and `A2AJsonRpcError`). This breadth suggests the module conflates several concerns—conversation management, protocol bridging, and planning—within a single boundary, which may complicate testing and change isolation. The absence of dependent modules indicates that consumers likely import directly from this namespace rather than through higher-level facades, placing the core module at the center of integration patterns.

For a file-level breakdown of the orchestrator loop, MCP connector logic, A2A caller implementation, and plan validator, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/core`, which enumerates all ten files and their individual responsibilities.

_Domain hint: `AI agent orchestration and integration platform (LLM tool-calling, MCP/A2A protocol integration)`_

## Responsibility

Provides the core orchestration and execution layer for the Reinvention AI Integration Hub, encompassing agentic conversation loops with LLM tool calling, MCP (Model Context Protocol) tool discovery and execution, Agent-to-Agent (A2A) protocol communication, planning workflows with validation and state machines, and dynamic skill/prompt loading. It coordinates multi-turn LLM interactions, handles tool approval flows, sanitizes messages, routes tool calls to MCP servers with tenant-based filtering, and emits SSE events for real-time planning lifecycle updates.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 27 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
