# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` module is the system's foundational data contract layer, defining all Pydantic schemas for tenant configuration, chat completions, agent registry entries, the A2A protocol, workflow planning, and context retrieval. With a public surface of 35 exported symbols—including `TenantConfig`, `ChatCompletionRequest`, `AgentRegistry`, and `AgenticMetadata`—this module provides the canonical representation of domain entities consumed throughout the integration hub. It has zero fan-in and zero fan-out, placing it at the dependency base of the architecture: every feature that manipulates tenant settings, orchestrates multi-agent workflows, or constructs RAG context imports from this package, yet it depends on no other application modules.

This isolation is by design, establishing models as a leaf module that enforces schema stability across the codebase. The `__init__.py` aggregates exports from specialized submodules like `a2a_protocol.py`, `agent_registry.py`, `chat_completion.py`, and `context_builder.py`, offering a single import path for consumers while keeping internal structure cohesive. Because zero modules depend on this one within the substrate's tracked scope, either the dependency tracking is incomplete or the consuming layers (handlers, services, orchestration logic) reside outside the analyzed module graph—a situation that warrants verification during onboarding.

For a complete file inventory and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/models`.

_Domain hint: `AI agent orchestration and integration platform (multi-tenant chat, agent registry with A2A protocol, workflow planning, and RAG/context-building)`_

## Responsibility

Central Pydantic model layer for the reinvention AI integration hub, defining all domain data structures including tenant configuration, chat completions, agent registry entries, the A2A (Agent-to-Agent) protocol v1.0, planning workflows, context building for Enterprise Memory retrieval, evaluation results, and workflow execution requests. The package's `__init__.py` re-exports models from several submodules to provide a unified access point for data contracts used across the application.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 35 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
