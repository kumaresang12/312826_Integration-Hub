# Module — `src/execution_service/executor` (LLD)

The `src/execution_service/executor` module sits at 14 files with zero fan-in and zero fan-out, indicating it exposes no public surface to the rest of the codebase and consumes no collaborators from sibling modules. This is an architectural anomaly: a module of this size would typically either export a coordinator interface for upstream callers or depend on adjacent services for agent invocation, token management, or event dispatch. The substrate confirms `public_surface` is empty and `collaborators` is an empty list, meaning `activity.py`, `agent_auth_provider.py`, `caller_token_store.py`, and `event_formatter.py` either contain only internal helpers or are invoked through a runtime indirection (reflection, dynamic import, or message-queue binding) not visible to static analysis.

Despite the absent static topology, the file purposes reveal a coherent internal design: `activity.py` orchestrates workflow steps and agent interactions, `agent_auth_provider.py` manages singleton credential caching, `caller_token_store.py` wraps Redis persistence, and `event_formatter.py` serializes execution state to SSE payloads. The presence of `README.md` and a lazy-loading `__init__.py` suggests the module was structured for independent deployment or plugin-style registration, which would explain why no import edges appear.

For the full file listing and per-file purposes that clarify how these 14 components compose the executor's internal contract, see the **Codebase Guide** entry for `src/execution_service/executor`.

## Responsibility

(no responsibility returned)

## At a glance

| Dimension | Value |
|---|---|
| Files | 14 |
| Public surface | 0 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | This is a README documentation file that explains the Journey Executor system architecture, its c… | — |
| `src/execution_service/executor/__init__.py` | This file serves as the package initializer for the executor module, providing lazy loading of ex… | `models`, `normalizer`, `activity`, … (+3) |
| `src/execution_service/executor/activity.py` | This file implements the core activity executor for steps in a workflow, handling agent invocatio… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | This file implements a singleton authentication provider that acquires, caches, and manages authe… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | This file provides a Redis-backed storage mechanism for caller tokens associated with execution I… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | Provides utilities for formatting execution step events into Server-Sent Events (SSE) format for… | `format_step_event_as_sse`, `_parse_step_number` |
| `src/execution_service/executor/execution_orchestrator.py` | Orchestrates the execution of normalized plans with real-time Server-Sent Events (SSE) streaming.… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | Provides detection mechanisms for Human-In-The-Loop (HITL) scenarios where agent execution must p… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file is responsible for managing authentication when calling marketplace agents. It handles… | `map_auth_type`, `get_marketplace_access_token`, `fetch_secret_details`, … (+3) |
| `src/execution_service/executor/mcp_tool_matcher.py` | Provides tool-matching strategies for multi-step workflow execution: a lightweight matcher for ma… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | Defines core data models for workflow execution including steps, plans, agents, events, results,… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | This file normalizes agent-matching payloads into executable plans by converting both phases and… | `PlanNormalizer` |
| `src/execution_service/executor/presigned_url_fetcher.py` | This file provides a utility class for fetching data from presigned URLs with timeout handling, U… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | This file implements the StepExecutor class, which sequentially executes normalized plans by walk… | `StepExecutor` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
