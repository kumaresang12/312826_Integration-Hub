# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` module defines the shared schema layer for the AI integration hub, exporting 59 Pydantic classes and enumerations that establish the contract vocabulary for chat completion, tenant configuration, workflow planning, and the Agent-to-Agent protocol. This module has zero fan-in and zero fan-out—it is a true leaf in the dependency graph, importing nothing from sibling modules and serving as the foundational data-contracts library upon which the rest of the system depends. The public surface includes `TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, `AgenticState`, `ToolCall`, and `MCPToolCallResult`, spanning nine files that organize models by domain slice (`a2a_protocol.py`, `agent_registry.py`, `chat_completion.py`, `context_builder.py`, `evaluation.py`).

The isolation of this module is an intentional layering choice: by keeping domain models free of internal dependencies, the hub ensures that schema evolution can occur without ripple effects and that downstream consumers see a stable, versioned interface. No other modules currently depend on this one within the analyzed subgraph, which may indicate that either the hub is decomposed into independent services or that the analysis scope captured only the models tier. The lack of degraded files and the clean separation of concerns make this an ideal entry point for understanding the system's data vocabulary before diving into orchestration or transport logic.

For a complete file listing and per-file purpose statements within this module, see the Codebase Guide entry for `src/reinvention_ai_integration_hub/models`.

_Domain hint: `AI/LLM integration hub — shared domain models for multi-tenant agent orchestration, chat completion, workflow planning, and Agent-to-Agent protocol`_

## Responsibility

This module defines the Pydantic data models and enumerations that form the shared schema layer for the AI integration hub. It covers tenant configuration, chat completion requests/responses, agent registry lifecycle, Agent-to-Agent (A2A) protocol messaging and discovery, context builder retrieval configuration, workflow planning and execution, and evaluation results. As an isolated module in the graph, it acts as a foundational contracts library defining the vocabulary of the system without importing from other internal modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 59 symbol(s) |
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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
