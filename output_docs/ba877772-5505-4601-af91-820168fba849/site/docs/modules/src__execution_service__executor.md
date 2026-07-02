# Module — `src/execution_service/executor`

_Domain hint: `Agentic workflow/journey execution orchestration (plan-driven multi-agent execution with MCP tool integration and human-in-the-loop support)`_

## Responsibility

This module implements the Journey Executor subsystem responsible for orchestrating the execution of normalized workflow plans within the execution service. It normalizes heterogeneous plan/agent-matching payloads into a canonical `NormalizedPlan`, sequentially executes each step through a three-tier resolution cascade (MCP tools → registered agents/direct API → LLM fallback), and streams lifecycle events as Server-Sent Events. It handles authentication for both agent-level (`AgentAuthProvider`) and marketplace agent (`marketplace_auth`) outbound calls, detects and manages Human-In-The-Loop scenarios (`HITLDetector`), matches workflow steps to concrete MCP tools (`MCPToolMatcher`/`DynamicMCPToolMatcher`), fetches presigned URL content, and persists caller tokens via Redis. The module is designed to be compatible with the Temporal workflow sandbox (via lazy loading in `__init__`) and exposes `ExecutionOrchestrator` as the primary entry point that composes `PlanNormalizer`, `StepExecutor`, and `Activity`/`ExecuteStepActivity` to bridge plans to streamed SSE output.

## Public surface

- `ExecutionOrchestrator`
- `StepExecutor`
- `Activity`
- `ExecuteStepActivity`
- `PlanNormalizer`
- `HITLDetector`
- `HITLScenario`
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`
- `AgentAuthProvider`
- `PresignedURLFetcher`
- `NormalizedPlan`
- `NormalizedStep`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `ExecutionResult`
- `StepContext`
- `HITLStepConfig`
- `HITLDecision`
- `HITLToolResponse`
- `AgentProtocol`
- `ExecutionStatus`
- `StepEventType`
- `resolve_marketplace_auth_headers`
- `resolve_agent_auth_token`
- `get_marketplace_access_token`
- `fetch_secret_details`
- `fetch_oauth_token_inline`
- `map_auth_type`
- `store_caller_token`
- `get_caller_token`
- `delete_caller_token`
- `format_step_event_as_sse`

## Collaborators

- `core.mcp_connector`
- `core.mcp_executor`
- `core.a2a_caller`
- `models.chat_completion`
- `models.tenant_config`
- `models.agent_registry`
- `services.agent_registry_service`
- `helpers.event_builder`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | Documentation file that describes the Journey Executor system, explaining its architecture, compo… | — |
| `src/execution_service/executor/__init__.py` | Serves as the package entry point for the executor module, providing lazy-loading of executor com… | `__getattr__` |
| `src/execution_service/executor/activity.py` | This file implements the core activity execution logic for workflow steps, including three-tier a… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | This file provides a singleton service responsible for acquiring, caching, and managing authentic… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | Provides a Redis-backed storage mechanism for caller tokens associated with executions, including… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | Provides formatting utilities for step execution events, converting them into Server-Sent Events… | `_parse_step_number`, `format_step_event_as_sse` |
| `src/execution_service/executor/execution_orchestrator.py` | Orchestrates execution plan workflows by normalizing plans, coordinating step execution, managing… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | This file detects Human-In-The-Loop (HITL) scenarios during tool execution by analyzing tool sche… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file is responsible for resolving authentication credentials for marketplace agents by excha… | `map_auth_type`, `get_marketplace_access_token`, `fetch_secret_details`, … (+3) |
| `src/execution_service/executor/mcp_tool_matcher.py` | Provides tool-matching logic for workflow execution by mapping workflow steps to specific MCP too… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | Defines Pydantic models and enums for the execution service workflow executor, representing norma… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | This file normalizes agent-matching payloads into executable plans by converting various input fo… | `PlanNormalizer`, `_coerce_depends_on` |
| `src/execution_service/executor/presigned_url_fetcher.py` | This file provides a utility class for fetching data from presigned URLs with validation, timeout… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | Implements a sequential step executor that processes normalized execution plans by executing each… | `StepExecutor` |

---

See also: [Modules index](index.md) — every module in this run.
