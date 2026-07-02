# Module — `src/reinvention_ai_integration_hub/core`

_Domain hint: `AI agent orchestration and Model Context Protocol (MCP) tool integration`_

## Responsibility

This module is the core orchestration layer of the AI integration hub, responsible for coordinating agentic LLM workflows with Model Context Protocol (MCP) tool execution. It provides the primary agentic decision loop (`AgenticOrchestrator`) that iteratively calls LLMs with available tools, manages tool discovery and chat completions via LiteLLM (`MCPConnector`), executes MCP tool calls with tenant filtering and retry logic (`MCPExecutor`), and handles tool approval workflows and decision responses (`ToolCallHandler`). It additionally supports agent-to-agent JSON-RPC communication (`A2ACaller`), plan generation validation (`PlanValidator`), workflow state management via a pure state machine (`WorkflowStateMachine`) and SSE event emission (`AgentActivityEmitter`, `PlanningFailedError`), and dynamic skill/prompt loading from markdown (`SkillsLoader`). The module appears self-contained per the graph (no fan-in/fan-out modules recorded), suggesting it is either the top-level entry point or the graph metadata is incomplete; per the file-level imports it consumes `models.chat_completion`, `models.tenant_config`, `models.planning`, and `services.agent_registry_service`.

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

## Collaborators

- `models.chat_completion`
- `models.tenant_config`
- `models.planning`
- `services.agent_registry_service`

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

See also: [Modules index](index.md) — every module in this run.
