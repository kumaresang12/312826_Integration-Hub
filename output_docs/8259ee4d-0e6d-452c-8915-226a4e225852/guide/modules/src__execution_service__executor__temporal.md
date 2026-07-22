# Module — `src/execution_service/executor/temporal`

_Domain hint: `Durable workflow orchestration for AI journey/plan execution (agent step execution with human-in-the-loop approvals)`_

## Responsibility

Implements the Temporal-backed execution backend for the execution service, providing durable workflow orchestration of journey plans and planning lifecycles. It defines the `JourneyExecutionWorkflow` and `PlanningWorkflow` along with their supporting activities (`resolve_and_execute_step`, `finalize_journey_execution`), an executor-specific Temporal client (`ExecutorTemporalClient`) for starting/querying/signaling workflows, an SSE streaming bridge (`TemporalExecutionStreamHelper`), embedded per-tenant workers (`EmbeddedTemporalWorker`), and internal handlers for HITL gating (`HITLHandler`) and tool/step execution with DAG-aware dependency resolution, concurrency control, retry classification, and cascade-skip semantics (`ToolExecutionHandler`, `dag_utils`, `errors`). The package uses lazy loading in `__init__.py` to expose these components as a cohesive namespace while avoiding heavyweight imports during worker validation.

## Public surface

- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `resolve_and_execute_step`
- `finalize_journey_execution`
- `ExecutorTemporalClient`
- `TemporalExecutionStreamHelper`
- `EmbeddedTemporalWorker`
- `HITLHandler`
- `ToolExecutionHandler`
- `ensure_sequential_deps`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `classify_step_failure`

## Collaborators

- `execution_service.executor.activity`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.executor.presigned_url_fetcher`
- `execution_service.core.finalize_execution`
- `execution_service.core.temporal_client`
- `execution_service.repositories.agent_registry_repository`
- `execution_service.repositories.tenant_config_repository`
- `execution_service.app`
- `services.temporal_service`
- `helpers.event_builder`
- `models.tenant_config`
- `utils.control_team_event_emitter`
- `temporalio`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | Documentation file that explains the Temporal execution backend architecture, including workflow… | — |
| `src/execution_service/executor/temporal/__init__.py` | This file serves as the main entry point for the Temporal executor package, implementing lazy loa… | `JourneyExecutionWorkflow`, `PlanningWorkflow`, `resolve_and_execute_step`, … (+4) |
| `src/execution_service/executor/temporal/activities.py` | Defines Temporal activities for the execution service, including resolving and executing journey… | `resolve_and_execute_step`, `finalize_journey_execution` |
| `src/execution_service/executor/temporal/client.py` | Provides an executor-specific Temporal client that manages journey execution workflows, including… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | This file provides DAG (Directed Acyclic Graph) utilities for managing execution dependencies bet… | `_extract_step_sort_key`, `ensure_sequential_deps`, `build_execution_dag`, … (+2) |
| `src/execution_service/executor/temporal/errors.py` | This file provides error classification utilities for Temporal workflow execution. It determines… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | This file implements HITLHandler, a class that manages all human-in-the-loop (HITL) interactions… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | Implements a Temporal workflow for managing a planning lifecycle with states (THINKING, PLAN_READ… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | This file provides a helper class that bridges Temporal workflow execution with Server-Sent Event… | `TemporalExecutionStreamHelper` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | This file implements the ToolExecutionHandler, which orchestrates the execution of individual ste… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | Manages embedded Temporal workers within the ih-server process, dynamically starting and stopping… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | Implements the main Temporal workflow (JourneyExecutionWorkflow) for executing journey plans as d… | `JourneyExecutionWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
