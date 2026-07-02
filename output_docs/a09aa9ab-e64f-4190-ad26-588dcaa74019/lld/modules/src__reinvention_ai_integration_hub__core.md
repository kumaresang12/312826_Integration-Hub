# Module — `src/reinvention_ai_integration_hub/core` (LLD)

The `src/reinvention_ai_integration_hub/core` module serves as the orchestration layer for agentic LLM workflows, binding Model Context Protocol tool execution to iterative chat completions. `AgenticOrchestrator` drives the decision loop: it queries LLMs with discovered tools, delegates execution to `MCPExecutor` (which applies tenant filtering and retry logic), and routes responses through `ToolCallHandler` for approval workflows. `MCPConnector` wraps LiteLLM and maintains the tool server map via `get_tool_server_map`, while `A2ACaller` handles agent-to-agent JSON-RPC calls using `build_message_params` and `call_a2a_jsonrpc`. The module's public surface exposes 27 symbols, reflecting composition over multiple concerns: orchestration, MCP integration, A2A communication, plan validation, and SSE event emission.

The substrate reports zero fan-in and zero fan-out modules, yet the file-level imports clearly consume `models.chat_completion`, `models.tenant_config`, `models.planning`, and `services.agent_registry_service`. This indicates either incomplete graph metadata or that `core` is treated as the top-level composition root with no recorded module-level dependencies. The collaborator count (4) and public surface breadth suggest this module integrates multiple workflows but exposes them through a single namespace, increasing coupling risk for any consumer that imports selectively.

For the ten files inside this directory—including `agentic_orchestrator.py`, `mcp_executor.py`, and `plan_validator.py`—see the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/core`, which enumerates each file's purpose and degradation status.

_Domain hint: `AI agent orchestration and Model Context Protocol (MCP) tool integration`_

## Responsibility

This module is the core orchestration layer of the AI integration hub, responsible for coordinating agentic LLM workflows with Model Context Protocol (MCP) tool execution. It provides the primary agentic decision loop (`AgenticOrchestrator`) that iteratively calls LLMs with available tools, manages tool discovery and chat completions via LiteLLM (`MCPConnector`), executes MCP tool calls with tenant filtering and retry logic (`MCPExecutor`), and handles tool approval workflows and decision responses (`ToolCallHandler`). It additionally supports agent-to-agent JSON-RPC communication (`A2ACaller`), plan generation validation (`PlanValidator`), workflow state management via a pure state machine (`WorkflowStateMachine`) and SSE event emission (`AgentActivityEmitter`, `PlanningFailedError`), and dynamic skill/prompt loading from markdown (`SkillsLoader`). The module appears self-contained per the graph (no fan-in/fan-out modules recorded), suggesting it is either the top-level entry point or the graph metadata is incomplete; per the file-level imports it consumes `models.chat_completion`, `models.tenant_config`, `models.planning`, and `services.agent_registry_service`.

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
- `get_skill_set`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/core/__init__.py` | This is the core module's initialization file that aggregates and exports the main components of… | `agentic_orchestrator`, `mcp_connector`, `mcp_executor`, … (+1) |
| `src/reinvention_ai_integration_hub/core/a2a_caller.py` | Provides A2A (Agent-to-Agent) communication functionality by implementing JSON-RPC 2.0 client for… | `A2ACallerError`, `A2ACardResolutionError`, `A2ASkillNotFoundError`, … (+6) |
| `src/reinvention_ai_integration_hub/core/agentic_orchestrator.py` | This file orchestrates the agentic decision-making loop, managing iterative LLM calls with tool a… | `AgenticOrchestrator` |
| `src/reinvention_ai_integration_hub/core/mcp_connector.py` | This file implements an HTTP-based connector (MCPConnector) that integrates LiteLLM with an MCP (… | `MCPConnector`, `get_tool_server_map` |
| `src/reinvention_ai_integration_hub/core/mcp_executor.py` | This file implements the MCPExecutor class, which is responsible for executing Model Context Prot… | `MCPExecutor` |
| `src/reinvention_ai_integration_hub/core/plan_validator.py` | Validates LLM-generated execution plans by running schema checks, dependency graph validation, de… | `PlanValidator` |
| `src/reinvention_ai_integration_hub/core/planning_orchestrator.py` | This file provides the orchestration infrastructure for agent planning workflows, including custo… | `PlanningFailedError`, `build_agent_activity_event`, `AgentActivityEmitter` |
| `src/reinvention_ai_integration_hub/core/skills_loader.py` | This file provides a dynamic skills loading system that parses and manages skills from markdown f… | `SkillsLoader`, `get_skills_loader`, `get_discovery_system_prompt`, … (+3) |
| `src/reinvention_ai_integration_hub/core/tool_call_handler.py` | This file is responsible for handling tool call execution, approval workflows, and decision respo… | `ToolCallHandler`, `generate_tool_description` |
| `src/reinvention_ai_integration_hub/core/workflow_state_machine.py` | This file implements a pure-logic state machine for managing workflow state transitions. It defin… | `InvalidTransitionError`, `WorkflowStateMachine` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
