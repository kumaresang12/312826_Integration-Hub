# Module — `src/reinvention_ai_integration_hub/core`

_Domain hint: `Agentic AI orchestration and tool integration (MCP/A2A protocols)`_

## Responsibility

Provides the core orchestration and execution engine for the Reinvention AI Integration Hub, coordinating agentic workflows that combine LLM reasoning (via LiteLLM) with MCP (Model Context Protocol) tool execution and A2A (Agent-to-Agent) protocol calls. It houses the `AgenticOrchestrator` decision loop, the `MCPConnector` for LiteLLM/MCP integration with tool discovery and streaming chat completions, the `MCPExecutor` for tenant-scoped tool invocation, the `ToolCallHandler` for approval workflows, and supporting infrastructure for multi-phase planning (`PlanningOrchestrator`, `PlanValidator`, `WorkflowStateMachine`) and skill loading (`SkillsLoader`). This module is isolated in the current dependency graph, exposing its primary components through the package's `__init__` for consumption by higher-level API/service layers.

## Public surface

- `AgenticOrchestrator`
- `MCPConnector`
- `MCPExecutor`
- `ToolCallHandler`
- `A2ACaller`
- `PlanValidator`
- `AgentActivityEmitter`
- `PlanningFailedError`
- `WorkflowStateMachine`
- `InvalidTransitionError`
- `SkillsLoader`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `get_all_skills_combined`
- `get_skill_set`
- `generate_tool_description`
- `fetch_agent_card`
- `call_a2a_jsonrpc`
- `build_message_params`
- `build_task_params`
- `get_tool_server_map`
- `replace_json_block`
- `replace_bare_json`

## Collaborators

- `models.chat_completion`
- `models.tenant_config`
- `models.planning`
- `services.agent_registry_service`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This file serves as the package initializer for the core module of the Reinvention AI Integration… | `core.agentic_orchestrator`, `core.mcp_connector`, `core.mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | This file provides a complete client implementation for calling A2A (Agent-to-Agent) protocol end… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+6) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | This file implements the AgenticOrchestrator class, which orchestrates an agentic decision loop t… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file implements MCPConnector, an HTTP-based connector class that integrates LiteLLM with MCP… | `MCPConnector`, `get_tool_server_map`, `replace_json_block`, … (+1) |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file provides the MCPExecutor class, which is responsible for executing MCP (Model Context P… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | This file implements validation logic for AI-generated execution plans. It parses raw LLM outputs… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file provides the PlanningOrchestrator infrastructure for coordinating multi-phase agent wor… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file provides a dynamic skills loading system that parses and retrieves skill definitions fr… | `SkillsLoader`, `get_skills_loader`, `get_discovery_system_prompt`, … (+3) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | Handles the execution and approval workflow for tool calls in the AI integration hub. Filters too… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | Implements a pure-logic state machine for managing workflow state transitions. Validates transiti… | `InvalidTransitionError`, `WorkflowStateMachine` |

---

See also: [Modules index](index.md) — every module in this run.
