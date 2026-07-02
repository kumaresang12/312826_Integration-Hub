# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` module serves as the canonical schema layer for the entire integration hub, defining 35 exported Pydantic models and enumerations that govern tenant configuration, chat completion interfaces, agent registry semantics, and the A2A Protocol v1.0 specification. Its public surface includes `TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, `AgentRegistry`, `A2AProtocol`, `AgentCard`, `A2AAgentCard`, `AgentSkill`, `AgentCapabilities`, `RuntimeConfig`, `ChatMessage`, and `ToolCall`, curated through `__init__.py` to present a stable contract while permitting submodule imports (`chat_completion.py`, `agent_registry.py`, `a2a_protocol.py`, `context_builder.py`, `evaluation.py`) for specialized schemas. Despite its role as the foundational data layer, this module exhibits zero fan-in and zero fan-out—no collaborators depend on it and it depends on no other modules within the codebase, a pattern that suggests either incomplete instrumentation of the dependency graph or that consumers import these models dynamically or via runtime reflection rather than static imports captured by the analysis tooling.

One file within the module is flagged as degraded (`chat_completion.py`), indicating a documentation gap or complexity hotspot in the request/response models that form the primary API contract. The isolation of this module—with no dependent or dependency modules recorded—means changes to these schemas propagate through the system via implicit contracts rather than statically traced edges, raising the risk of breaking changes that won't surface until runtime. For an enumeration of the nine files that compose this schema layer and their individual purposes, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/models`.

_Domain hint: `AI/LLM integration platform — multi-tenant orchestration of agents, chat completions, workflows, and agent-to-agent protocol interoperability`_

> ⚠️ This module summary is **degraded** — the underlying responsibility line was produced without a real LLM response. Treat it as a heuristic anchor; the tables below come from substrate.

## Responsibility

This module defines the core Pydantic data models and enumerations for the Reinvention AI Integration Hub, providing schemas for tenant configuration, chat completion requests/responses, agent registry and lifecycle management, A2A (Agent-to-Agent) Protocol v1.0 communication, context building and retrieval from Enterprise Memory, workflow planning and execution, and evaluation results. It acts as the canonical schema layer shared across the application, exposing a curated subset (`TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, `AgentRegistry`, `A2AProtocol`) via its package `__init__` while making additional models available through direct submodule imports.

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
- `ChatCompletionRequest`
- `ChatCompletionResponse`
- `AgentRegistry`
- `A2AProtocol`
- `AgentCard`
- `A2AAgentCard`
- `AgentSkill`
- `AgentCapabilities`
- `RuntimeConfig`
- `ChatMessage`
- `ToolCall`
- `AgenticMetadata`
- `ConversationSummary`
- `AskModeConfig`
- `WorkflowAskModeConfig`
- `LlmCacheConfig`
- `ContextBuilderConfig`
- `ProjectContext`
- `RetrievedContext`
- `AskModeResult`
- `JourneyPhase`
- `RetrievalStrategy`
- `Workflow`
- `Plan`
- `PlanPhase`
- `PlanStep`
- `WorkflowState`
- `CreateWorkflowRequest`
- `WorkflowResponse`
- `ExecuteRequest`
- `EvaluationResult`
- `FaithfulnessResult`
- `AccuracyResult`
- `convert_legacy_agent_card_to_a2a`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This file serves as the package initializer for the models module, aggregating and re-exporting m… | `TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, … (+2) |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | This file defines the A2A (Agent-to-Agent) Protocol data models for agent communication, discover… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | Defines Pydantic models and enumerations for agent registration, configuration, and management in… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` ⚠️ | This file defines Pydantic models for chat completion requests and responses, including support f… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines Pydantic configuration models and data structures for the Context Builder syste… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines data models for AI evaluation results, including evaluation phases, statuses, and structu… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | Defines the ExecuteRequest model for workflow execution requests. This file provides a Pydantic m… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | Defines comprehensive data models for workflow planning and lifecycle management, including state… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | Defines tenant-specific configuration models for the AI integration hub, including Ask Mode routi… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
