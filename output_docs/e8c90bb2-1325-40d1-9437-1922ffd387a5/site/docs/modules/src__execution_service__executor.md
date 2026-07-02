# Module — `src/execution_service/executor`

_Domain hint: `Agentic workflow/journey execution — orchestrating multi-step AI agent plans with MCP tool invocation, authenticated agent-to-agent calls, human-in-the-loop approval, and SSE event streaming`_

## Responsibility

Implements the core journey/plan execution engine for the execution service. It normalizes raw agent-matching payloads into ordered executable plans, resolves each step to an execution target (MCP tool, registered agent API, or LLM fallback), performs authenticated tool/agent invocations (including OAuth, marketplace token exchange, and caller-token propagation via Redis), detects Human-In-The-Loop (HITL) scenarios, and streams step-level lifecycle events as SSE to consumers. The layered design (validation via `normalizer`, preparation via `mcp_tool_matcher`/`agent_auth_provider`/`marketplace_auth`, execution via `activity` + `step_executor` orchestrated by `execution_orchestrator`) supports both hardcoded demo flows and dynamic LLM-driven tool matching. Per its `__init__.py`, symbols are lazily imported to remain safe inside Temporal workflow sandboxes. The module is currently graph-isolated (no recorded fan-in/out), so external consumers aren't identified from the graph.

## Public surface

- `ExecutionOrchestrator`
- `StepExecutor`
- `Activity`
- `ExecuteStepActivity`
- `PlanNormalizer`
- `MCPToolMatcher`
- `DynamicMCPToolMatcher`
- `HITLDetector`
- `HITLScenario`
- `AgentAuthProvider`
- `resolve_marketplace_auth_headers`
- `resolve_agent_auth_token`
- `get_marketplace_access_token`
- `PresignedURLFetcher`
- `format_step_event_as_sse`
- `store_caller_token`
- `get_caller_token`
- `delete_caller_token`
- `NormalizedPlan`
- `NormalizedStep`
- `ResolvedAgent`
- `StepResult`
- `StepEvent`
- `StepEventType`
- `ExecutionResult`
- `ExecutionStatus`
- `AgentProtocol`
- `HITLStepConfig`
- `HITLDecision`
- `HITLToolResponse`
- `StepContext`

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
- `redis.asyncio`
- `httpx`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/README.md` | Provides comprehensive documentation for the Journey Executor system, explaining its architecture… | — |
| `src/execution_service/executor/__init__.py` | This file serves as the package initializer for the executor module, providing lazy imports of ke… | `__getattr__`, `models`, `normalizer`, … (+4) |
| `src/execution_service/executor/activity.py` | This file implements the core activity execution logic for a workflow system. It orchestrates ste… | `Activity`, `ExecuteStepActivity` |
| `src/execution_service/executor/agent_auth_provider.py` | This file provides a singleton service for acquiring, caching, and managing authentication tokens… | `AgentAuthProvider` |
| `src/execution_service/executor/caller_token_store.py` | Provides a Redis-backed store for managing caller authentication tokens associated with execution… | `store_caller_token`, `get_caller_token`, `delete_caller_token` |
| `src/execution_service/executor/event_formatter.py` | This file is responsible for formatting execution step events into Server-Sent Events (SSE) forma… | `format_step_event_as_sse`, `_parse_step_number` |
| `src/execution_service/executor/execution_orchestrator.py` | This file orchestrates the execution of plans by normalizing them, executing steps, and streaming… | `ExecutionOrchestrator` |
| `src/execution_service/executor/hitl_detector.py` | Provides detection logic for Human-In-The-Loop (HITL) scenarios during tool execution, identifyin… | `HITLScenario`, `HITLDetector` |
| `src/execution_service/executor/marketplace_auth.py` | This file handles authentication for marketplace agents by managing token exchange, credential re… | `map_auth_type`, `get_marketplace_access_token`, `fetch_secret_details`, … (+3) |
| `src/execution_service/executor/mcp_tool_matcher.py` | Provides tool-matching logic that maps workflow plan steps to MCP tools, supporting both hardcode… | `MCPToolMatcher`, `DynamicMCPToolMatcher` |
| `src/execution_service/executor/models.py` | Defines Pydantic models and enums for the execution service, including execution plan structures,… | `AgentProtocol`, `ExecutionStatus`, `StepEventType`, … (+10) |
| `src/execution_service/executor/normalizer.py` | This file is responsible for normalizing agent-matching payloads (in either phases or matches for… | `PlanNormalizer`, `_coerce_depends_on` |
| `src/execution_service/executor/presigned_url_fetcher.py` | This file provides a utility class for securely fetching data from presigned URLs with validation… | `PresignedURLFetcher` |
| `src/execution_service/executor/step_executor.py` | This file implements StepExecutor, which sequentially executes normalized plan steps by resolving… | `StepExecutor` |

---

See also: [Modules index](index.md) — every module in this run.
