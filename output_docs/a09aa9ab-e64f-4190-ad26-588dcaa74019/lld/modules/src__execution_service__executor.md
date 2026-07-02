# Module — `src/execution_service/executor` (LLD)

The `src/execution_service/executor` module serves as the core journey runtime for the execution service, normalizing heterogeneous agent-matched plans into a canonical `NormalizedPlan` and driving step-by-step execution through a Temporal-compatible `Activity` pattern. It resolves each step to an execution target—MCP tools, A2A protocol agents, HTTP APIs, or LLM fallback—and manages authentication for outbound agent calls via `AgentAuthProvider`, `marketplace_auth`, and a Redis-backed `caller_token_store`. The public surface includes `ExecutionOrchestrator`, `StepExecutor`, `PlanNormalizer`, `HITLDetector`, and `ExecuteStepActivity`, exposing both high-level orchestration and granular step execution primitives. This 25-symbol surface signals a composition root with substantial responsibility layering: plan normalization, step resolution, HITL pause detection, presigned URL content fetching, and SSE-based progress streaming through `event_formatter`.

The module draws on nine collaborators spanning `core.mcp_connector`, `core.mcp_executor`, `core.a2a_caller`, `models.chat_completion`, `models.tenant_config`, `models.agent_registry`, `services.agent_registry_service`, `helpers.event_builder`, and `utils.control_team_event_emitter`, yet its fan-in and fan-out both register zero. This isolation indicates the module is either a subsystem entry point or its consumers—likely Temporal workflows or external service boundaries—fall outside the analyzed dependency scope. Without visible dependents, onboarding engineers should verify how `ExecutionOrchestrator` is invoked at runtime and whether the activity pattern creates an implicit coupling layer not captured in static analysis.

For the fourteen files constituting this module—including `activity.py`, `agent_auth_provider.py`, `caller_token_store.py`, and `event_formatter.py`—consult the Codebase Guide entry for `src/execution_service/executor`.

_Domain hint: `AI agent workflow orchestration and execution (journey/plan runtime with HITL support)`_

## Responsibility

This module is the core Journey Executor for the execution service, responsible for taking agent-matched journey plans and executing them sequentially step-by-step. It normalizes heterogeneous plan payloads into a canonical `NormalizedPlan`, resolves each step to an execution target (MCP tools via `MCPToolMatcher`, A2A protocol agents, direct HTTP APIs, or LLM fallback), and drives execution through a Temporal-compatible `Activity` pattern. It handles authentication for outbound agent calls (via `AgentAuthProvider`, `marketplace_auth`, and a Redis-backed `caller_token_store`), detects and manages Human-in-the-Loop (HITL) pauses through `HITLDetector`, fetches presigned URL content, and streams progress to clients as Server-Sent Events via `event_formatter` and the top-level `ExecutionOrchestrator`. The graph indicates this module is currently isolated in the dependency graph (no tracked fan-in/fan-out), suggesting it is either a self-contained subsystem entry point or its consumers are outside the analyzed scope.

## At a glance

| Dimension | Value |
|---|---|
| Files | 14 |
| Public surface | 25 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ExecutionOrchestrator`
- `StepExecutor`
- `ExecuteStepActivity`
- `Activity`
- `PlanNormalizer`
- `HITLDetector`
- `HITLScenario`
- `NormalizedPlan`
- `NormalizedStep`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `StepEventType`
- `ExecutionResult`
- `ExecutionStatus`
- `HITLToolResponse`
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`
- `AgentAuthProvider`
- `PresignedURLFetcher`
- `format_step_event_as_sse`
- `store_caller_token`
- `get_caller_token`
- `delete_caller_token`
- `resolve_marketplace_auth_headers`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | This README documentation file explains the Journey Executor system, which is responsible for seq… | — |
| `src/execution_service/executor/__init__.py` | This file serves as the package initializer for the executor module, providing lazy imports for a… | `NormalizedStep`, `NormalizedPlan`, `ResolvedAgent`, … (+13) |
| `src/execution_service/executor/activity.py` | This file implements the core Activity pattern for Temporal-based workflow execution, specificall… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | This file provides a singleton authentication provider that manages token acquisition and caching… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | This file provides an async Redis-backed store for managing caller authentication tokens associat… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | This file is responsible for formatting execution events, particularly StepEvent objects, into Se… | `format_step_event_as_sse`, `_parse_step_number` |
| `src/execution_service/executor/execution_orchestrator.py` | This file orchestrates the execution of normalized plans by coordinating plan normalization, step… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | This file implements detection logic for Human-in-the-Loop (HITL) scenarios during tool execution… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file handles authentication and authorization for marketplace agents by exchanging tokens, f… | `map_auth_type`, `get_marketplace_access_token`, `fetch_secret_details`, … (+3) |
| `src/execution_service/executor/mcp_tool_matcher.py` | Provides tool matching logic for MCP-based workflows, supporting both hardcoded market-research d… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | This file defines data models and enumerations for workflow execution, including step representat… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | Normalizes agent-matching payloads (in phases or matches format) into executable NormalizedPlan o… | `PlanNormalizer`, `_coerce_depends_on` |
| `src/execution_service/executor/presigned_url_fetcher.py` | Provides a utility class for securely fetching data from presigned URLs with comprehensive valida… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | This file implements a sequential execution engine for normalized plans. It processes steps one b… | `StepExecutor` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
