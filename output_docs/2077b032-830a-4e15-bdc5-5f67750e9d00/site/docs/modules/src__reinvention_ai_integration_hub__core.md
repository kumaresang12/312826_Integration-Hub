# Module — `src/reinvention_ai_integration_hub/core`

_Domain hint: `AI agent orchestration and tool integration (MCP/A2A protocols) for a multi-tenant AI hub`_

## Responsibility

This module is the core orchestration layer of the Reinvention AI Integration Hub, responsible for coordinating agentic AI workflows across MCP (Model Context Protocol) and A2A (Agent-to-Agent) integrations. It implements an iterative decision loop (`AgenticOrchestrator`) that invokes LLMs with tool support, discovers and injects tools from MCP servers (`MCPConnector`), executes tool calls with tenant-scoped allowlists and retries (`MCPExecutor`), and gates sensitive operations behind user approval (`ToolCallHandler`). It also provides supporting infrastructure for planning workflows — plan schema/dependency validation (`PlanValidator`), lifecycle SSE event emission (`PlanningOrchestrator`), state transition management (`WorkflowStateMachine`) — plus remote agent invocation over JSON-RPC (`A2ACaller`) and dynamic loading of markdown-based prompt skills (`SkillsLoader`).

## Public surface

- `AgenticOrchestrator`
- `MCPConnector`
- `MCPExecutor`
- `ToolCallHandler`
- `A2ACaller`
- `fetch_agent_card`
- `call_a2a_jsonrpc`
- `PlanValidator`
- `WorkflowStateMachine`
- `InvalidTransitionError`
- `PlanningFailedError`
- `AgentActivityEmitter`
- `build_agent_activity_event`
- `SkillsLoader`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `generate_tool_description`

## Collaborators

- `models.chat_completion`
- `models.tenant_config`
- `models.planning`
- `services.agent_registry_service`
- `helpers.claude_skill_loader`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This file serves as the core module's package initializer for the Reinvention AI Integration Hub.… | `agentic_orchestrator`, `mcp_connector`, `mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | This file provides a high-level client implementation for calling A2A (Agent-to-Agent) protocol e… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+6) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | This file implements the AgenticOrchestrator, which manages an iterative agentic decision loop th… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file implements an HTTP-based connector (MCPConnector) for integrating LiteLLM with MCP (Mod… | `MCPConnector`, `get_tool_server_map`, `replace_json_block`, … (+1) |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file implements MCPExecutor, which executes Model Context Protocol (MCP) tool calls by routi… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | Validates LLM-generated plans by performing schema validation, dependency checking, description c… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file provides orchestration for AI agent planning workflows, including lifecycle event emiss… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file provides a dynamic skills loading system that parses and manages AI prompts/skills from… | `SkillsLoader`, `get_skills_loader`, `get_discovery_system_prompt`, … (+2) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | This file is responsible for handling tool call execution workflows, including checking whether t… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | Provides a pure-logic state machine for managing workflow state transitions. Defines valid state… | `InvalidTransitionError`, `WorkflowStateMachine` |

---

See also: [Modules index](index.md) — every module in this run.
