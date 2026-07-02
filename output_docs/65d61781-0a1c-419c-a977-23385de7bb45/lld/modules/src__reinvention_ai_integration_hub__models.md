# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` module serves as the canonical schema layer for the entire integration hub, housing Pydantic definitions for tenant configuration, chat completion flows (including agentic and MCP tool invocations), agent registry CRUD, the A2A Protocol v1.0 specification (with `A2AAgentCard`, `A2ATask`, `A2AProtocol`), context retrieval from Enterprise Memory, workflow orchestration, and evaluation tracking. Its public surface exports 41 symbols—including `TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, `AgentRegistry`, and the full A2A suite—via `__init__.py`, establishing a stable contract for request validation and response serialization throughout the codebase. The nine constituent files (`a2a_protocol.py`, `agent_registry.py`, `chat_completion.py`, `context_builder.py`, `evaluation.py`, and four others) partition the schema domain cleanly, with no degraded files recorded.

Critically, this module registers zero fan-in and zero fan-out edges, meaning no static import relationships were detected during graph construction. This isolation is anomalous for a models package; either consumers import these types dynamically (via string-based resolution or plugin loaders), the analysis scope excluded downstream modules, or the schemas are referenced only at runtime through FastAPI dependency injection and serialization boundaries. Reviewers should verify whether API route handlers, service layers, or workflow engines do in fact depend on these definitions—if so, the missing edges indicate a gap in static analysis coverage rather than genuine decoupling.

For the complete file inventory and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/models`.

_Domain hint: `AI/LLM integration platform — multi-tenant orchestration of chat completions, agent registries, agent-to-agent protocols, and workflow planning`_

## Responsibility

This module centralizes all Pydantic data models used across the Reinvention AI Integration Hub, defining the schemas for tenant configuration, chat completion (including agentic workflows and MCP tool calls), agent registry with lifecycle operations, the Agent-to-Agent (A2A) Protocol v1.0 (agent cards, tasks, messages, authentication), context building from Enterprise Memory, workflow planning and execution, and evaluation result tracking. It acts as the shared type/schema layer for the application, exporting core models via its `__init__.py` for use by other modules. The graph indicates this module is currently isolated (no fan-in/fan-out edges detected), suggesting it is either consumed dynamically or the graph analysis did not capture its consumers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 41 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TenantConfig`
- `ChatCompletionRequest`
- `ChatCompletionResponse`
- `AgentRegistry`
- `A2AProtocol`
- `A2AAgentCard`
- `A2ATask`
- `AgentCard`
- `AgentSkill`
- `AgentCapabilities`
- `AgentRegistryCreate`
- `AgentRegistryUpdate`
- `AgentUploadResponse`
- `ChatMessage`
- `ToolCall`
- `AgenticState`
- `MCPProviderFields`
- `ContextBuilderConfig`
- `ProjectContext`
- `ChatContext`
- `RetrievedContext`
- `ContextBuildResult`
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
- `ValidationResult`
- `ExecuteRequest`
- `EvaluationResult`
- `FaithfulnessResult`
- `AccuracyResult`
- `AskModeConfig`
- `WorkflowAskModeConfig`
- `LlmCacheConfig`
- _… and 1 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This is the models package initialization file that aggregates and re-exports all model classes f… | `TenantConfig`, `ChatCompletionRequest`, `ChatCompletionResponse`, … (+2) |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | This file defines the complete data model for the Agent-to-Agent (A2A) Protocol v1.0, including a… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | Defines comprehensive Pydantic data models for agent registry management in an AI integration hub… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` | Defines Pydantic models and enums for chat completion requests and responses in an AI integration… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines configuration models and data structures for the Context Builder component, whi… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines Pydantic models and enums for tracking evaluation results of chat responses, including fa… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | Defines a Pydantic model for workflow execution requests. It specifies the request body structure… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | Defines Pydantic models for workflow planning and execution, including workflow states, validatio… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | Defines Pydantic configuration models for tenant-level settings, including Ask Mode routing, Work… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
