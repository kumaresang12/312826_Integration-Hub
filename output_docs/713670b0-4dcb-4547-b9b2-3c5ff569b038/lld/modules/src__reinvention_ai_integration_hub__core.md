# Module — `src/reinvention_ai_integration_hub/core` (LLD)

The `src/reinvention_ai_integration_hub/core` module serves as the orchestration and execution engine for agentic workflows, combining LLM reasoning with MCP tool discovery and A2A protocol invocation. Despite exporting a substantial public surface—24 symbols including `AgenticOrchestrator`, `MCPConnector`, `MCPExecutor`, `ToolCallHandler`, and `WorkflowStateMachine`—this module currently exhibits zero fan-in and zero fan-out in the dependency graph, indicating it is either newly introduced or intended for consumption by layers not yet captured in the static analysis (likely API or service entry points that import from the package root). The four collaborators it references—`models.chat_completion`, `models.tenant_config`, `models.planning`, and `services.agent_registry_service`—are drawn from adjacent top-level packages, suggesting this module composes domain primitives rather than defining them.

This isolation pattern places `core` in an unusual position: architecturally it reads as a composition root (orchestrating multi-phase planning via `PlanningOrchestrator` and `PlanValidator`, tenant-scoped tool execution, and streaming chat completions), yet the absence of measured dependents implies either the analysis window excludes the consuming application layer or the module's integration is incomplete. The public surface is cleanly partitioned—connector logic (`MCPConnector`, `A2ACaller`), execution (`MCPExecutor`), workflow state (`WorkflowStateMachine`, `InvalidTransitionError`), and skill loading (`SkillsLoader`, `get_skills_loader`)—but reviewers should verify where `AgenticOrchestrator` and `ToolCallHandler` are instantiated to understand the module's actual role in the call graph.

For a file-level breakdown of `agentic_orchestrator.py`, `mcp_connector.py`, `mcp_executor.py`, and the remaining seven components, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/core`.

_Domain hint: `Agentic AI orchestration and tool integration (MCP/A2A protocols)`_

## Responsibility

Provides the core orchestration and execution engine for the Reinvention AI Integration Hub, coordinating agentic workflows that combine LLM reasoning (via LiteLLM) with MCP (Model Context Protocol) tool execution and A2A (Agent-to-Agent) protocol calls. It houses the `AgenticOrchestrator` decision loop, the `MCPConnector` for LiteLLM/MCP integration with tool discovery and streaming chat completions, the `MCPExecutor` for tenant-scoped tool invocation, the `ToolCallHandler` for approval workflows, and supporting infrastructure for multi-phase planning (`PlanningOrchestrator`, `PlanValidator`, `WorkflowStateMachine`) and skill loading (`SkillsLoader`). This module is isolated in the current dependency graph, exposing its primary components through the package's `__init__` for consumption by higher-level API/service layers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 24 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
