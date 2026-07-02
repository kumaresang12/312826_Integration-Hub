# Module — `src/reinvention_ai_integration_hub/models` (LLD)

The `src/reinvention_ai_integration_hub/models` directory functions as a pure schema layer with zero fan-in and zero fan-out recorded in the graph, signaling that while it exports 58 symbols across twelve primary types—`TenantConfig`, `ChatMessage`, `ChatCompletionRequest`, `AgentDefinition`, `A2AMessage`, and others—no direct module-to-module dependency edges have been captured. This isolation is typical of a Pydantic data-model package intended for import by service, API, and orchestration layers that lie outside the current analysis scope; the absence of collaborators does not indicate the module is unused, but rather that its consumers are either in separate repositories or not yet instrumented. The `__init__.py` re-exports the primary models to offer a single import surface, while nine files beneath it partition schemas by concern: `chat_completion.py` for OpenAI-compatible request/response envelopes, `agent_registry.py` for agent registration and discovery, `a2a_protocol.py` for Agent-to-Agent Protocol v1.0 messaging, `context_builder.py` for retrieval configuration, `evaluation.py` for result tracking, and additional files covering workflow planning lifecycle and tool metadata.

Because the module carries no internal logic—only type definitions and validation rules—it serves as a contract layer between producers and consumers of structured data. The lack of recorded dependents means architects reviewing this page will need to trace symbol usage manually or consult import scanners to understand which handlers, routers, or background workers actually instantiate `ChatCompletionRequest` or serialize `AgenticMetadata`. For a file-by-file breakdown of the nine schema modules and their exported symbols, consult the Codebase Guide entry for this same module path.

## Responsibility

Central Pydantic data-model layer for the Reinvention AI Integration Hub, defining schemas for multi-tenant configuration, chat completions with agentic/MCP tool support, agent registration under the A2A Protocol v1.0, agent-to-agent messaging and discovery, workflow planning lifecycle (from creation through validation, approval, and execution), evaluation results, and context-builder retrieval configurations. The package `__init__` re-exports the primary models (`TenantConfig`, `ChatMessage`, `ChatCompletionRequest`/`Response`, `AgentDefinition`, `AgentRegistry`, `A2AMessage`, `A2AProtocol`) to provide a unified import surface for consumers across the hub. The graph block marks this module as isolated with no recorded fan-in/fan-out, indicating it is a pure schema module intended to be depended on by service, API, and orchestration layers elsewhere in the codebase.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 58 symbol(s) |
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
- `ToolOption`
- `AgenticMetadata`
- `ToolCall`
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
- `AuthType`
- `ManifestType`
- `RuntimeConfig`
- `A2AAgentCard`
- `A2AAgentProvider`
- `A2AAgentSkill`
- `A2AAgentCapabilities`
- `A2ATask`
- `TaskState`
- `TaskArtifact`
- `TaskMessage`
- `SendMessageRequest`
- _… and 18 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/models/__init__.py` | This is a models package initializer that centralizes imports and re-exports key data model class… | `TenantConfig`, `ChatMessage`, `ChatCompletionRequest`, … (+5) |
| `src/reinvention_ai_integration_hub/models/a2a_protocol.py` | This file defines the complete data model for the Agent-to-Agent (A2A) communication protocol, in… | `ProtocolBinding`, `TaskState`, `SecuritySchemeType`, … (+21) |
| `src/reinvention_ai_integration_hub/models/agent_registry.py` | This file defines comprehensive Pydantic models and enumerations for agent registration, configur… | `AgentType`, `AgentProvider`, `AgentProtocol`, … (+10) |
| `src/reinvention_ai_integration_hub/models/chat_completion.py` | Defines Pydantic models and enums for chat completion requests and responses, including support f… | `AgenticState`, `ToolOption`, `AgenticMetadata`, … (+11) |
| `src/reinvention_ai_integration_hub/models/context_builder.py` | This file defines configuration models and data structures for the Context Builder component, whi… | `JourneyPhase`, `RetrievalStrategy`, `EnterpriseMemorySourceConfig`, … (+10) |
| `src/reinvention_ai_integration_hub/models/evaluation.py` | Defines Pydantic models and enumerations for representing evaluation results, including evaluatio… | `EvaluationPhase`, `EvaluationStatus`, `FaithfulnessResult`, … (+2) |
| `src/reinvention_ai_integration_hub/models/execute_request.py` | Defines the Pydantic request model for executing approved workflows via the POST /v1/execute/stre… | `ExecuteRequest` |
| `src/reinvention_ai_integration_hub/models/planning.py` | This file defines the complete data model for AI-driven workflow planning, including workflow sta… | `WorkflowState`, `ValidationSeverity`, `ValidationResult`, … (+7) |
| `src/reinvention_ai_integration_hub/models/tenant_config.py` | This file defines Pydantic models for multi-tenant configuration, controlling LLM routing, cachin… | `AskModeConfig`, `WorkflowAskModeConfig`, `LlmCacheConfig`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__models.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
