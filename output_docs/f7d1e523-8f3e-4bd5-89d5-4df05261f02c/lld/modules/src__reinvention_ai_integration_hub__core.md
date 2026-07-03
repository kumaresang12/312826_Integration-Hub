# Module — `src/reinvention_ai_integration_hub/core` (LLD)

The `src/reinvention_ai_integration_hub/core` module serves as the runtime composition root for the entire agentic orchestration platform, exposing a public surface of 28 symbols that mediate between user requests, LLM decision loops, Model Context Protocol tool servers, and remote agents. Its exported `AgenticOrchestrator` drives multi-turn LLM workflows, while `MCPConnector` handles HTTP-based communication with external MCP backends via LiteLLM, performing tool discovery, caching, and streaming. `MCPExecutor` routes parsed tool calls to their registered handlers, and `ToolCallHandler` manages the approval and execution lifecycle for each invocation. Planning infrastructure — `PlanValidator`, `PlanningOrchestrator`, `WorkflowStateMachine` — coordinates validation, SSE event emission, and state transitions for complex workflows. The `A2ACaller` and its sibling functions (`fetch_agent_card`, `call_a2a_jsonrpc`, `build_message_params`) implement the Agent-to-Agent protocol for cross-agent communication, raising `A2ACallerError` and `A2ACardResolutionError` when remote lookups or invocations fail.

With zero fan-in and zero fan-out at the module level, `core` appears isolated in the module dependency graph, yet its collaborators list shows it reaching directly into `models.chat_completion`, `models.tenant_config`, `models.planning`, `services.agent_registry_service`, and `helpers.claude_skill_loader`, as well as HTTP libraries (`fastapi`, `httpx`, `requests`) and the external LiteLLM backend. This pattern suggests `core` acts as a self-contained orchestration layer that imports domain models and service clients rather than exporting reusable primitives to downstream modules. For the ten files that implement this responsibility — including `agentic_orchestrator.py`, `mcp_connector.py`, `mcp_executor.py`, `a2a_caller.py`, and `plan_validator.py` — consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/core`.

_Domain hint: `Agentic AI orchestration and Model Context Protocol (MCP) tool integration platform`_

## Responsibility

This module is the core execution engine of the Reinvention AI Integration Hub, orchestrating agentic AI workflows end-to-end. It provides the `AgenticOrchestrator` for multi-turn LLM decision loops, `MCPConnector` for HTTP-based communication with Model Context Protocol backends via LiteLLM (including tool discovery, caching, and streaming), `MCPExecutor` for routing and executing MCP tool calls, and `ToolCallHandler` for managing tool approval and execution workflows. It also includes planning infrastructure (`PlanValidator`, `PlanningOrchestrator` with SSE event emission, `WorkflowStateMachine` for state transitions), an `A2ACaller` for Agent-to-Agent protocol communication, and a `SkillsLoader` for dynamically loading markdown-based AI prompts/skills. Together these components form the runtime that mediates between user requests, LLMs, MCP tool servers, and remote agents.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 28 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `AgenticOrchestrator`
- `MCPConnector`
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
- `PlanValidator`
- `PlanningFailedError`
- `AgentActivityEmitter`
- `build_agent_activity_event`
- `WorkflowStateMachine`
- `InvalidTransitionError`
- `SkillsLoader`
- `get_skills_loader`
- `get_discovery_system_prompt`
- `get_journey_builder_prompt`
- `get_all_skills_combined`
- `get_tool_server_map`
- `replace_json_block`
- `replace_bare_json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This file serves as the core module's package initializer for the Reinvention AI Integration Hub.… | `agentic_orchestrator`, `mcp_connector`, `mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | This file provides a high-level client implementation for calling A2A (Agent-to-Agent) protocol e… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+6) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | This file implements the AgenticOrchestrator, which manages an iterative agentic decision loop th… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file implements the MCPConnector class, which serves as an HTTP-based connector for integrat… | `MCPConnector`, `get_tool_server_map`, `replace_json_block`, … (+1) |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file implements MCPExecutor, which executes Model Context Protocol (MCP) tool calls by routi… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | Validates LLM-generated plans by performing schema validation, dependency checking, description c… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file provides orchestration for AI agent planning workflows, including lifecycle event emiss… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file provides a dynamic skills loading system that parses and manages AI prompts/skills from… | `SkillsLoader`, `get_skills_loader`, `get_discovery_system_prompt`, … (+2) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | This file is responsible for handling tool call execution workflows, including checking whether t… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | Provides a pure-logic state machine for managing workflow state transitions. Defines valid state… | `InvalidTransitionError`, `WorkflowStateMachine` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
