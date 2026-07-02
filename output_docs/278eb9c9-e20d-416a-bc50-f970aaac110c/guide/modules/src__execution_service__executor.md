# Module — `src/execution_service/executor`

## Responsibility

(no responsibility returned)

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

See also: [Modules index](index.md) — every module in this run.
