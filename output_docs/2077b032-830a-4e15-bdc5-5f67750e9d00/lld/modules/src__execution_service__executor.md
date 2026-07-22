# Module — `src/execution_service/executor` (LLD)

The `src/execution_service/executor` module implements the Journey Executor subsystem, a three-layer pipeline that transforms normalized plans into orchestrated, streamable executions. It exposes a public surface of twelve classes—`ExecutionOrchestrator`, `StepExecutor`, `ExecuteStepActivity`, `PlanNormalizer`, `MCPToolMatcher`, `DynamicMCPToolMatcher`, `HITLDetector`, `AgentAuthProvider`, and `PresignedURLFetcher` among them—that together coordinate step execution against MCP tools, HTTP APIs, A2A agents, and LLM fallbacks. The module handles agent/marketplace authentication (OAuth2, JWT, API key flows) with caching, Human-In-The-Loop detection and approval orchestration, caller token storage in Redis, verbose response persistence in MinIO, and formats step events as SSE for real-time client streaming.

Despite declaring nine collaborators—including `core.mcp_connector`, `core.mcp_executor`, `models.chat_completion`, `services.agent_registry_service`, and `helpers.event_builder`—the module exhibits zero fan-in and zero fan-out, positioning it as an isolated leaf in the dependency graph. This isolation signals that no other module imports from `executor`'s public surface, meaning the Journey Executor operates as a self-contained engine invoked only by external runtime mechanisms (likely Temporal workflows or direct HTTP endpoints outside the static import graph). The absence of dependents makes the module easy to test and deploy independently but also suggests potential underutilization or an opportunity to expose reusable orchestration primitives.

For detailed file-level responsibilities—including `activity.py`, `agent_auth_provider.py`, `caller_token_store.py`, and `event_formatter.py` across fifteen total files—consult the Codebase Guide entry for this module.

_Domain hint: `Agent workflow / journey execution orchestration (multi-agent plan execution with HITL and tool invocation)`_

## Responsibility

Implements the Journey Executor subsystem responsible for turning normalized plans into orchestrated, streamable executions. It provides a three-layer pipeline — normalization (`PlanNormalizer`), preparation/resolution (agent + tool matching, auth resolution), and execution (`StepExecutor`, `ExecuteStepActivity`, `ExecutionOrchestrator`) — that runs steps against MCP tools, direct HTTP APIs, A2A agents, or LLM fallbacks. It manages Human-In-The-Loop (HITL) detection and approval flows, agent/marketplace authentication (OAuth2, JWT, API keys) with caching, caller token storage in Redis, verbose response storage in MinIO, presigned URL fetching, and formats step events as SSE for real-time streaming to clients. The module is isolated in the dependency graph, functioning as a self-contained execution engine within the execution_service.

## At a glance

| Dimension | Value |
|---|---|
| Files | 15 |
| Public surface | 36 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ExecutionOrchestrator`
- `StepExecutor`
- `ExecuteStepActivity`
- `Activity`
- `PlanNormalizer`
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`
- `HITLDetector`
- `HITLScenario`
- `AgentAuthProvider`
- `PresignedURLFetcher`
- `VerboseStorageClient`
- `get_verbose_storage`
- `store_caller_token`
- `get_caller_token`
- `delete_caller_token`
- `resolve_agent_auth_headers`
- `resolve_marketplace_auth_headers`
- `resolve_agent_auth_token`
- `fetch_secret_details`
- `fetch_oauth_token_inline`
- `map_auth_type`
- `format_step_event_as_sse`
- `NormalizedPlan`
- `NormalizedStep`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `StepEventType`
- `StepContext`
- `ExecutionResult`
- `ExecutionStatus`
- `AgentProtocol`
- `HITLStepConfig`
- `HITLDecision`
- `HITLToolResponse`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | Provides comprehensive documentation for the Journey Executor system, explaining its architecture… | — |
| `src/execution_service/executor/__init__.py` | This file serves as the package initializer for the executor module, providing lazy imports of ke… | `__getattr__`, `models`, `normalizer`, … (+4) |
| `src/execution_service/executor/activity.py` | This file implements the core step execution logic for a workflow system. It defines ExecuteStepA… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | This file implements a singleton authentication provider that acquires, caches, and manages authe… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | Provides a dual-layer token store (in-memory cache + Redis) for storing, retrieving, and deleting… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | Provides formatting utilities for execution events, specifically converting step execution events… | `_parse_step_number`, `format_step_event_as_sse` |
| `src/execution_service/executor/execution_orchestrator.py` | This file orchestrates the execution of plans by normalizing them, executing steps, and streaming… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | Provides detection logic for Human-In-The-Loop (HITL) scenarios during tool execution, identifyin… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file is responsible for resolving authentication credentials and headers for marketplace age… | `map_auth_type`, `get_contribution_id_from_metadata`, `has_inline_auth_credentials`, … (+6) |
| `src/execution_service/executor/mcp_tool_matcher.py` | Provides tool-matching logic that maps workflow plan steps to MCP tools, supporting both hardcode… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | Defines Pydantic models and enums for workflow execution, including step definitions, execution s… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | This file is responsible for normalizing agent-matching payloads (in either phases or matches for… | `PlanNormalizer`, `_coerce_depends_on` |
| `src/execution_service/executor/presigned_url_fetcher.py` | This file provides a utility class for securely fetching data from presigned URLs with validation… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | This file implements a sequential step executor that processes normalized plan steps one at a tim… | `StepExecutor` |
| `src/execution_service/executor/verbose_storage.py` | Provides MinIO-backed storage for verbose agent responses with upload, presigned URL generation,… | `VerboseStorageClient`, `get_verbose_storage` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
