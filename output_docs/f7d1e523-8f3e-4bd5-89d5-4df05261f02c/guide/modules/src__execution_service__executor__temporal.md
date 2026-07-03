# Module — `src/execution_service/executor/temporal`

_Domain hint: `Durable workflow orchestration for AI journey/plan execution with human-in-the-loop review`_

## Responsibility

This module implements the Temporal-based execution backend for the execution service, orchestrating durable, long-running journey plan executions via Temporal workflows and activities. It provides the main `JourneyExecutionWorkflow` for DAG-based, parallel step execution with human-in-the-loop (HITL) gates, a `PlanningWorkflow` for managing multi-stage planning lifecycles (THINKING → PLAN_READY → APPROVED → COMPLETE), and the `resolve_and_execute_step` activity that resolves agents from a registry and executes steps with tool-result streaming back to the parent workflow via signals. Supporting components include a domain-specific `ExecutorTemporalClient` (extending a generic Temporal service client) for starting/signaling/querying workflows, an `EmbeddedTemporalWorker` providing per-tenant task-queue isolation inside the ih-server process, a `TemporalExecutionStreamHelper` that bridges workflow events to SSE streams, and internal helpers for DAG construction/cycle detection (`dag_utils`), HITL signal handling (`HITLHandler`), tool/step execution orchestration with retries and cascade-skip (`ToolExecutionHandler`), and retryability classification (`errors`). The package uses lazy imports in `__init__.py` to avoid pulling problematic dependencies during worker validation.

## Public surface

- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `resolve_and_execute_step`
- `ExecutorTemporalClient`
- `TemporalExecutionStreamHelper`
- `EmbeddedTemporalWorker`
- `HITLHandler`
- `ToolExecutionHandler`
- `classify_step_failure`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `ensure_sequential_deps`

## Collaborators

- `services.temporal_service`
- `execution_service.executor.activity`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.executor.presigned_url_fetcher`
- `execution_service.repositories.agent_registry_repository`
- `execution_service.repositories.tenant_config_repository`
- `execution_service.app`
- `helpers.event_builder`
- `models.tenant_config`
- `utils.control_team_event_emitter`
- `temporalio`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | Documentation file that explains the Temporal execution backend architecture, including workflow… | — |
| `src/execution_service/executor/temporal/__init__.py` | This file serves as the main entry point for the Temporal executor package, implementing lazy loa… | `JourneyExecutionWorkflow`, `PlanningWorkflow`, `resolve_and_execute_step`, … (+4) |
| `src/execution_service/executor/temporal/activities.py` | Defines Temporal activities for executing journey steps, including resolving agent metadata from… | `resolve_and_execute_step`, `_signal_tool_result`, `_resolve_agent_from_metadata`, … (+2) |
| `src/execution_service/executor/temporal/client.py` | Provides an executor-specific Temporal client that manages journey execution workflows, including… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | This file provides DAG (Directed Acyclic Graph) utilities for managing execution dependencies bet… | `_extract_step_sort_key`, `ensure_sequential_deps`, `build_execution_dag`, … (+2) |
| `src/execution_service/executor/temporal/errors.py` | This file provides error classification utilities for Temporal workflow execution. It determines… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | This file implements HITLHandler, a class that manages all human-in-the-loop (HITL) interactions… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | Implements a Temporal workflow for managing a planning lifecycle with states (THINKING, PLAN_READ… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | This file provides a helper class that bridges Temporal workflow execution with Server-Sent Event… | `TemporalExecutionStreamHelper` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | This file implements the ToolExecutionHandler, which orchestrates the execution of individual ste… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | Manages embedded Temporal workers within the ih-server process, providing per-tenant task queue i… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | Defines the main Temporal workflow for orchestrating journey plan execution with durable state, p… | `JourneyExecutionWorkflow` |

---

See also: [Modules index](index.md) — every module in this run.
