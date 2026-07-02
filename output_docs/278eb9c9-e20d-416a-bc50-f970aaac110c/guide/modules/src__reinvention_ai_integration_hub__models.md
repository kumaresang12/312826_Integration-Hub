# Module — `src/reinvention_ai_integration_hub/models`

_Domain hint: `Enterprise AI integration platform — tenant-aware chat completion, agent registry/A2A interoperability, and workflow planning`_

## Responsibility

Defines the canonical Pydantic data models and enums for the Reinvention AI Integration Hub, covering tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with A2A Protocol Agent Cards, agent-to-agent messaging and task lifecycle, context builder retrieval configuration across journey phases, evaluation results (faithfulness/accuracy), workflow planning (plans, phases, steps, validation), and workflow execution requests. Serves as the shared schema layer exposing validated request/response types and domain entities for use across the hub.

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

See also: [Modules index](index.md) — every module in this run.
