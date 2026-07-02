# Module — `src/reinvention_ai_integration_hub/models`

_Domain hint: `AI agent orchestration and integration platform (multi-tenant chat, agent registry with A2A protocol, workflow planning, and RAG/context-building)`_

## Responsibility

Central Pydantic model layer for the reinvention AI integration hub, defining all domain data structures including tenant configuration, chat completions, agent registry entries, the A2A (Agent-to-Agent) protocol v1.0, planning workflows, context building for Enterprise Memory retrieval, evaluation results, and workflow execution requests. The package's `__init__.py` re-exports models from several submodules to provide a unified access point for data contracts used across the application.

## Public surface

- `TenantConfig`
- `AskModeConfig`
- `WorkflowAskModeConfig`
- `LlmCacheConfig`
- `ChatCompletionRequest`
- `ChatCompletionResponse`
- `ChatMessage`
- `AgenticMetadata`
- `ToolCall`
- `AgentRegistry`
- `AgentCard`
- `AgentType`
- `AgentProvider`
- `RuntimeConfig`
- `A2AAgentCard`
- `A2ATask`
- `SendMessageRequest`
- `SendMessageResponse`
- `AgentDiscoveryQuery`
- `convert_legacy_agent_card_to_a2a`
- `Workflow`
- `Plan`
- `PlanStep`
- `WorkflowState`
- `CreateWorkflowRequest`
- `WorkflowResponse`
- `ContextBuilderConfig`
- `RetrievedContext`
- `ChatContext`
- `AskModeResult`
- `JourneyPhase`
- `EvaluationResult`
- `FaithfulnessResult`
- `AccuracyResult`
- `ExecuteRequest`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This file serves as the package initialization module for the models directory, aggregating and r… | — |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | Defines Pydantic models for the Agent-to-Agent (A2A) Protocol v1.0, including agent discovery car… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | Defines Pydantic models and enums for agent registry management, including agent identity, capabi… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` | Defines Pydantic models and enumerations for chat completion requests and responses, including su… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines configuration models and data structures for the Context Builder, which retriev… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines data models for evaluation workflows, including phases, statuses, and result types for fa… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | This file defines the ExecuteRequest model for representing workflow execution requests. It uses… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | Defines Pydantic models representing the planning domain: workflows, plans, phases, steps, valida… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | Defines Pydantic models for comprehensive tenant-level configuration settings, including Ask Mode… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
