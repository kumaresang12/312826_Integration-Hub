# Module — `src/execution_service/executor/temporal` (LLD)

The `src/execution_service/executor/temporal` module serves as the composition root for the durable workflow orchestration layer, defining both `JourneyExecutionWorkflow` and `PlanningWorkflow` alongside the `ExecutorTemporalClient` that external callers use to start, signal, and query them. Its public surface of 14 symbols spans workflow definitions, activities (`resolve_and_execute_step`, `finalize_journey_execution`), the `EmbeddedTemporalWorker` runtime, and specialized handlers (`HITLHandler`, `ToolExecutionHandler`) that encapsulate human-in-the-loop gating and DAG-aware step execution with retry classification and cascade-skip semantics. The module exhibits zero fan-in and fan-out because it sits at the service boundary — no other modules import from it, and it does not re-export collaborators — yet it directly depends on 15 collaborators spanning `execution_service.executor.activity`, `execution_service.repositories.agent_registry_repository`, and `execution_service.core.temporal_client`, reflecting its role as the orchestration façade that composes lower-level execution primitives.

Internally, `dag_utils.py` provides `build_execution_dag`, `ensure_sequential_deps`, and `detect_dag_cycle` to translate plan dependencies into an execution graph, while `errors.py` classifies failures into retryable, terminal, and user-actionable categories. The `TemporalExecutionStreamHelper` bridges durable workflows to SSE streams, and `__init__.py` employs lazy loading to defer heavyweight imports during worker validation. This packaging strategy keeps the public surface cohesive while isolating import costs from the validation path.

For the complete file inventory and per-file purposes within `src/execution_service/executor/temporal`, consult the **Codebase Guide** entry for this module, which enumerates all 12 source files including `activities.py`, `client.py`, `workflows.py`, and the internal handler modules.

_Domain hint: `Durable workflow orchestration for AI journey/plan execution (agent step execution with human-in-the-loop approvals)`_

## Responsibility

Implements the Temporal-backed execution backend for the execution service, providing durable workflow orchestration of journey plans and planning lifecycles. It defines the `JourneyExecutionWorkflow` and `PlanningWorkflow` along with their supporting activities (`resolve_and_execute_step`, `finalize_journey_execution`), an executor-specific Temporal client (`ExecutorTemporalClient`) for starting/querying/signaling workflows, an SSE streaming bridge (`TemporalExecutionStreamHelper`), embedded per-tenant workers (`EmbeddedTemporalWorker`), and internal handlers for HITL gating (`HITLHandler`) and tool/step execution with DAG-aware dependency resolution, concurrency control, retry classification, and cascade-skip semantics (`ToolExecutionHandler`, `dag_utils`, `errors`). The package uses lazy loading in `__init__.py` to expose these components as a cohesive namespace while avoiding heavyweight imports during worker validation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 12 |
| Public surface | 14 symbol(s) |
| Collaborators | 15 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor__temporal.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
