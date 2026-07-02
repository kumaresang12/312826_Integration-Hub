# Module — `src/execution_service/executor` (LLD)

The `src/execution_service/executor` module serves as the runtime engine for agent-matched plans, orchestrating multi-step AI workflows from normalized plan payload through completion or human-in-the-loop handoff. `ExecutionOrchestrator` drives the lifecycle—SSE event streaming, HITL detection, step sequencing—while `StepExecutor` resolves each step's agent through a three-tier cascade: MCP tools via `core.mcp_connector`, registered agents via `services.agent_registry_service`, or LLM fallback via `core.mcp_executor`. `Activity` and `ExecuteStepActivity` handle the protocol diversity—MCP, A2A (via `core.a2a_caller`), direct HTTP—with tool-chain orchestration and dynamic payload construction. The public surface exposes twelve symbols including `PlanNormalizer`, `NormalizedStep`, `StepResult`, and `ExecutionStatus`, but the substrate shows zero fan-in and zero fan-out; this module is marked isolated to remain safe inside Temporal workflow sandboxes, relying on lazy imports in `__init__.py` to avoid eager side effects.

The collaborator set spans nine dependencies—`models.chat_completion`, `models.tenant_config`, `models.agent_registry`, `helpers.event_builder`, `utils.control_team_event_emitter`—yet none are recorded as formal dependency_modules, suggesting these imports either live outside the modular DAG or represent cross-cutting utilities. Supporting concerns include `AgentAuthProvider` for token caching, `caller_token_store` for Redis-backed session tokens, `MCPToolMatcher` and `DynamicMCPToolMatcher` for tool resolution, and `HITLDetector` for scenario branching. For the fourteen files and their individual responsibilities, consult the Codebase Guide entry for `src/execution_service/executor`.

_Domain hint: `AI agent workflow orchestration and execution (multi-agent journey/plan runtime with HITL)`_

## Responsibility

This module implements the Journey Executor subsystem responsible for taking agent-matched plans and executing them end-to-end. It normalizes heterogeneous plan payloads into ordered steps (`PlanNormalizer`), orchestrates the full execution lifecycle including SSE event streaming and HITL response handling (`ExecutionOrchestrator`), sequentially runs each step by resolving agents/tools through a 3-tier cascade of MCP tools, registered agents, and LLM fallback (`StepExecutor`), and performs the actual agent invocation over multiple protocols — MCP, A2A, and direct HTTP — with tool-chain orchestration and LLM-driven payload construction (`Activity`/`ExecuteStepActivity`). Supporting concerns include authentication token management for agents and marketplace calls (`AgentAuthProvider`, `marketplace_auth`, `caller_token_store`), human-in-the-loop scenario detection (`HITLDetector`), MCP tool matching (`MCPToolMatcher`, `DynamicMCPToolMatcher`), presigned URL fetching, and SSE event formatting. The package is marked isolated in the graph and exposes its API lazily via `__init__.py` to remain safe inside Temporal workflow sandboxes.

## At a glance

| Dimension | Value |
|---|---|
| Files | 14 |
| Public surface | 26 symbol(s) |
| Collaborators | 9 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ExecutionOrchestrator`
- `StepExecutor`
- `Activity`
- `ExecuteStepActivity`
- `PlanNormalizer`
- `NormalizedStep`
- `NormalizedPlan`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `ExecutionResult`
- `ExecutionStatus`
- `StepEventType`
- `HITLToolResponse`
- `HITLDetector`
- `HITLScenario`
- `AgentAuthProvider`
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`
- `PresignedURLFetcher`
- `format_step_event_as_sse`
- `store_caller_token`
- `get_caller_token`
- `delete_caller_token`
- `resolve_marketplace_auth_headers`
- `resolve_agent_auth_token`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | This README.md file documents the Journey Executor system, describing its architecture, component… | — |
| `src/execution_service/executor/__init__.py` | This file serves as the main entry point for the executor module, providing lazy imports of execu… | `NormalizedStep`, `NormalizedPlan`, `ResolvedAgent`, … (+13) |
| `src/execution_service/executor/activity.py` | This file implements the core workflow step execution logic for the execution service, handling a… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | This file provides a singleton authentication provider that manages and caches authentication tok… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | This file provides a Redis-backed store for managing caller authentication tokens associated with… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | Formats execution step events into Server-Sent Events (SSE) format for streaming to clients. Hand… | `format_step_event_as_sse`, `_parse_step_number` |
| `src/execution_service/executor/execution_orchestrator.py` | This file implements ExecutionOrchestrator, which manages the end-to-end execution of plans by no… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | This file implements a detection system for human-in-the-loop (HITL) scenarios during tool execut… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file is responsible for managing authentication when calling marketplace agents, including f… | `map_auth_type`, `get_marketplace_access_token`, `fetch_secret_details`, … (+3) |
| `src/execution_service/executor/mcp_tool_matcher.py` | Provides tool-matching logic for MCP-based workflow execution by mapping workflow steps to approp… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | Defines data models and enums for workflow execution in the execution service, including step nor… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | This file normalizes agent-matching payloads into executable plans by converting various input fo… | `PlanNormalizer`, `_coerce_depends_on` |
| `src/execution_service/executor/presigned_url_fetcher.py` | Provides a utility class for fetching data from presigned URLs with validation, timeout handling,… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | This file implements the StepExecutor class, which sequentially executes steps from normalized pl… | `StepExecutor` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
