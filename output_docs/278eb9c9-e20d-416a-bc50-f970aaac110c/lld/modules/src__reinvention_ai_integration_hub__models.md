# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` module operates as a pure schema layer with zero fan-in and zero fan-out, defining 69 exported symbols—including `TenantConfig`, `ChatCompletionRequest`, `AgenticState`, and `ToolCall`—that form the canonical Pydantic types for the entire integration hub. Its responsibility spans tenant configuration, chat completion (agentic workflows and MCP tool calls), agent registry with A2A Protocol Agent Cards, agent-to-agent messaging, context builder retrieval configuration, evaluation results, and workflow planning. This module has no collaborators and no dependents recorded in the call graph, suggesting it exists upstream of all runtime logic as a shared vocabulary consumed by services that import its types but do not expose functions the models themselves would call.

The public surface includes request/response envelopes (`ChatCompletionResponse`, `ChatCompletionChoice`, `ChatCompletionUsage`), domain entities (`AgenticMetadata`, `WorkflowAskModeConfig`, `LlmCacheConfig`), and interoperability contracts (`a2a_protocol.py`, `agent_registry.py`). With nine files—`chat_completion.py`, `context_builder.py`, `evaluation.py`, and others—the module remains non-degraded and tightly scoped to schema definition. The absence of fan-in indicates that no other module in the substrate currently records a static call into this directory; runtime consumers likely import these types at module load without triggering edges the call-graph analysis captured.

For the file-level breakdown and individual model purposes, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/models`, which enumerates all nine schema files and their specific domains.

_Domain hint: `Enterprise AI integration platform — tenant-aware chat completion, agent registry/A2A interoperability, and workflow planning`_

## Responsibility

Defines the canonical Pydantic data models and enums for the Reinvention AI Integration Hub, covering tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with A2A Protocol Agent Cards, agent-to-agent messaging and task lifecycle, context builder retrieval configuration across journey phases, evaluation results (faithfulness/accuracy), workflow planning (plans, phases, steps, validation), and workflow execution requests. Serves as the shared schema layer exposing validated request/response types and domain entities for use across the hub.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 69 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TenantConfig`
- `AskModeConfig`
- `WorkflowAskModeConfig`
- `LlmCacheConfig`
- `ChatMessage`
- `ChatCompletionRequest`
- `ChatCompletionResponse`
- `ChatCompletionChoice`
- `ChatCompletionUsage`
- `AgenticState`
- `AgenticMetadata`
- `ToolCall`
- `MCPToolCallResult`
- `MCPProviderFields`
- `DocumentReference`
- `ConversationSummary`
- `AgentDefinition`
- `AgentRegistry`
- `AgentCard`
- `AgentSkill`
- `AgentCapabilities`
- `AgentType`
- `AgentProvider`
- `AgentProtocol`
- `AgentRegistryCreate`
- `AgentRegistryUpdate`
- `AgentUploadResponse`
- `A2AAgentCard`
- `A2ATask`
- `A2AMessage`
- `A2AProtocol`
- `SendMessageRequest`
- `SendMessageResponse`
- `GetTaskRequest`
- `GetTaskResponse`
- `CancelTaskRequest`
- `CancelTaskResponse`
- `AgentDiscoveryQuery`
- `AgentDiscoveryResult`
- `TaskState`
- _… and 29 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This file serves as the package initializer for the models module, exposing key model classes and… | `TenantConfig`, `ChatMessage`, `ChatCompletionRequest`, … (+5) |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | This file defines the complete Agent-to-Agent (A2A) Protocol data models using Pydantic, includin… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | Defines comprehensive data models for an agent registry system, including agent metadata, capabil… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` | Defines Pydantic models and enums for chat completion API requests and responses, including suppo… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines the configuration models and data structures for the Context Builder system, wh… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines data models for evaluating chat responses, including evaluation phases, statuses, and res… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | This file defines the request model for executing a workflow, allowing optional specification of… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | Defines the domain models for workflow planning, including workflow lifecycle states, plan struct… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | This file defines Pydantic models for per-tenant configuration settings, covering Ask Mode routin… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
