# Module — `src/execution_service/executor` (LLD)

The `src/execution_service/executor` module houses the Journey Executor, a sequential orchestration engine that transforms agent-matched journey plans into executable workflows and runs them step by step through a three-tier strategy: MCP tool chains, direct agent API calls, or LLM fallback. It exposes a public surface of sixteen symbols—notably `ExecuteStepActivity`, `PlanNormalizer`, `ExecutionResult`, and `StepEventType`—that define the contracts for plan normalization, step execution, and streaming progress events as Server-Sent Events (SSE) to clients. The module handles multi-modal authentication (JWT, OAuth2, API keys, token exchange) via `agent_auth_provider.py` and `caller_token_store.py`, and implements Human-in-the-Loop checkpoint rehydration for Temporal workflow resumption when a step requires user intervention.

Despite its central role in workflow execution, the dependency graph shows zero fan-in and zero fan-out at the module boundary, signaling that higher-level Temporal workflow entry points import this module lazily or through indirection not captured in static analysis. The substrate lists nine collaborators—`core.mcp_connector`, `core.mcp_executor`, `core.a2a_caller`, `models.agent_registry`, `services.agent_registry_service`, and `utils.control_team_event_emitter` among them—indicating tight coupling to MCP tooling, agent registry lookups, and event emission infrastructure. This isolation pattern suggests the executor is invoked as an activity function within a workflow coordinator rather than imported directly by sibling modules.

For file-level detail on `activity.py`, `event_formatter.py`, and the authentication providers, consult the Codebase Guide entry for this module.

_Domain hint: `AI agent workflow orchestration / journey execution`_

## Responsibility

This module implements the Journey Executor, a sequential execution engine responsible for running agent-matched journey plans in the execution service. It normalizes agent-matching payloads into ordered executable plans, resolves step dependencies, and executes each step through a three-tier strategy (MCP tool chains, direct agent API calls, or LLM fallback). It manages authentication for agent/marketplace calls (JWT, OAuth2, API keys, token exchange), detects and handles Human-in-the-Loop (HITL) scenarios with checkpoint rehydration for Temporal workflow resumption, matches workflow steps to MCP tools both statically and via LLM-driven semantic matching, and streams real-time execution progress as Server-Sent Events (SSE) to clients. The graph indicates it is isolated (no recorded fan-in/fan-out at the module boundary), suggesting it is accessed via lazy imports from higher-level workflow entry points not captured in the dependency graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 14 |
| Public surface | 16 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `NormalizedStep`
- `NormalizedPlan`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `ExecutionResult`
- `ExecutionStatus`
- `StepEventType`
- `HITLToolResponse`
- `PlanNormalizer`
- `Activity`
- `ExecuteStepActivity`
- `StepExecutor`
- `ExecutionOrchestrator`
- `HITLDetector`
- `HITLScenario`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | Documentation file that explains the Journey Executor system, which is a sequential execution eng… | — |
| `src/execution_service/executor/__init__.py` | This file serves as the main entry point for the executor package, providing lazy imports of exec… | `NormalizedStep`, `NormalizedPlan`, `ResolvedAgent`, … (+13) |
| `src/execution_service/executor/activity.py` | This file defines the core workflow execution engine that orchestrates agent step execution via t… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | Provides a singleton service for acquiring, caching, and managing authentication tokens for agent… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | Provides asynchronous Redis-backed storage for caller authentication tokens associated with execu… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | This file formats step execution events into Server-Sent Events (SSE) for streaming to clients. I… | `format_step_event_as_sse`, `_parse_step_number` |
| `src/execution_service/executor/execution_orchestrator.py` | This file implements the ExecutionOrchestrator class, which coordinates plan execution by normali… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | This file provides detection logic for Human-In-The-Loop (HITL) scenarios during agent tool execu… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file manages authentication for marketplace agent calls, including token exchange, OAuth tok… | `map_auth_type`, `get_marketplace_access_token`, `fetch_secret_details`, … (+3) |
| `src/execution_service/executor/mcp_tool_matcher.py` | This file implements tool-matching logic for MCP (Model Context Protocol) workflows. It provides… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | Defines the core data models for the execution service, including execution plans, steps, results… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | This file is responsible for normalizing agent-matching payloads into executable plans with order… | `PlanNormalizer`, `_coerce_depends_on` |
| `src/execution_service/executor/presigned_url_fetcher.py` | This file provides a utility class for fetching data from presigned URLs with validation, timeout… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | Provides the StepExecutor class responsible for sequentially executing normalized plans by walkin… | `StepExecutor` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
