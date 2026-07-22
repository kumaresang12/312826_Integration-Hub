# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` module functions as the system's canonical schema layer, exporting 83 Pydantic models and enumerations that other modules import for validation, serialization, and ORM interop. It surfaces core types like `TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, `AgenticState`, and `ToolCall`, alongside specialized schemas for the A2A Protocol (`a2a_protocol.py`), agent registry entries (`agent_registry.py`), context building for enterprise memory retrieval (`context_builder.py`), evaluation results (`evaluation.py`), and workflow planning and execution. With zero collaborators and zero fan-in or fan-out, this module sits in isolation — a leaf package that depends on no other project modules and exports only data contracts, ensuring downstream consumers can import these definitions without pulling in application logic or side effects.

This isolation makes `models` a stable, low-churn dependency anchor; changes here ripple to all consumers, so the public surface must remain disciplined. The absence of internal dependencies also means the module can serve as a shared import for both the core hub and any satellite services that need to speak the same wire format. Because the substrate shows no dependent modules, either the dependency graph omits service-layer imports or the system has not yet wired these schemas into handlers — a point worth verifying during onboarding.

For a complete file inventory and per-file purposes within `src/reinvention_ai_integration_hub/models`, consult the Codebase Guide entry for this module.

## Responsibility

Defines the canonical Pydantic data models and enumerations for the AI integration hub, covering tenant configuration, chat completions, agent registry entries (including A2A Protocol agent cards, tasks, and discovery), context building for enterprise memory retrieval, evaluation results, workflow planning/execution, and workflow execution requests. Acts as the shared schema layer that other modules import for request/response validation, ORM interop, and inter-service serialization. Marked isolated in the graph, indicating it's a leaf schema package with no internal dependencies on other project modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 83 symbol(s) |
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
- `ToolOption`
- `MCPToolCallResult`
- `MCPProviderFields`
- `DocumentReference`
- `ConversationSummary`
- `ConversationSummaryPrompt`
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
- `ManifestType`
- `AuthType`
- `RuntimeConfig`
- `A2AAgentCard`
- `A2AAgentSkill`
- `A2AAgentCapabilities`
- `A2AAgentProvider`
- `A2ATask`
- `TaskState`
- `TaskArtifact`
- `TaskMessage`
- `SecurityScheme`
- _… and 43 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This file serves as the package initializer for the models module, aggregating and re-exporting m… | `TenantConfig`, `ChatMessage`, `ChatCompletionRequest`, … (+3) |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | This file defines the comprehensive data models for the Agent-to-Agent (A2A) Protocol, including… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | Defines comprehensive Pydantic models and enumerations for agent registry management, including a… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` | Defines Pydantic models for chat completion requests and responses, including support for agentic… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines the configuration models and data structures for the Context Builder component,… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines Pydantic models and enumerations for evaluation results in the AI integration hub, includ… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | Defines a Pydantic model for workflow execution requests, capturing the workflow identifier and o… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | Defines the core data models for workflow planning and execution, including enums for workflow st… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | Defines the comprehensive tenant configuration model hierarchy for the AI integration hub, includ… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
