# Module — `src/reinvention_ai_integration_hub/models`

_Domain hint: `AI/LLM integration hub — shared domain models for multi-tenant agent orchestration, chat completion, workflow planning, and Agent-to-Agent protocol`_

## Responsibility

This module defines the Pydantic data models and enumerations that form the shared schema layer for the AI integration hub. It covers tenant configuration, chat completion requests/responses, agent registry lifecycle, Agent-to-Agent (A2A) protocol messaging and discovery, context builder retrieval configuration, workflow planning and execution, and evaluation results. As an isolated module in the graph, it acts as a foundational contracts library defining the vocabulary of the system without importing from other internal modules.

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
- `ToolCall`
- `MCPToolCallResult`
- `AgentRegistry`
- `AgentRegistryCreate`
- `AgentRegistryUpdate`
- `AgentUploadResponse`
- `AgentCard`
- `AgentSkill`
- `AgentCapabilities`
- `AgentType`
- `AgentProvider`
- `AgentProtocol`
- `AuthType`
- `A2AAgentCard`
- `A2ATask`
- `TaskState`
- `SendMessageRequest`
- `SendMessageResponse`
- `GetTaskRequest`
- `GetTaskResponse`
- `CancelTaskRequest`
- `CancelTaskResponse`
- `AgentDiscoveryQuery`
- `AgentDiscoveryResult`
- `convert_legacy_agent_card_to_a2a`
- `convert_legacy_skill_to_a2a`
- `JourneyPhase`
- `RetrievalStrategy`
- `ContextBuilderConfig`
- `ProjectContext`
- _… and 19 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This file serves as the package initializer for the models module, aggregating and re-exporting m… | `TenantConfig`, `ChatMessage`, `ChatCompletionRequest`, … (+3) |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | This file defines the comprehensive data models for the Agent-to-Agent (A2A) Protocol, including… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | Defines Pydantic models and enumerations for agent registry management, including agent types, pr… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` | Defines Pydantic models for chat completion requests and responses, including support for agentic… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines the configuration models and data structures for the Context Builder component,… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines Pydantic models and enumerations for evaluation results in the AI integration hub, includ… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | Defines a Pydantic model for workflow execution requests, capturing the workflow identifier and o… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | Defines the core data models for workflow planning and execution, including enums for workflow st… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | Defines the comprehensive tenant configuration model hierarchy for the AI integration hub, includ… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
