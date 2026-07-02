# Module — `src/execution_service/executor/temporal` (LLD)

The `src/execution_service/executor/temporal` module implements the durable workflow orchestration layer for multi-tenant AI agent journeys, exposing `JourneyExecutionWorkflow` and `PlanningWorkflow` as its primary workflow definitions alongside `ExecutorTemporalClient` for lifecycle management and `EmbeddedTemporalWorker` for in-process task queue operation. It orchestrates DAG-based parallel step execution with dependency resolution through `build_execution_dag` and `resolve_and_execute_step`, enforces concurrency throttling, and coordinates human-in-the-loop approval gates via `HITLHandler`. The public surface includes `TemporalExecutionStreamHelper` for real-time SSE event streaming adaptation and `ToolExecutionHandler` for step-level execution delegation, ensuring durable resumability across tenant boundaries.

Despite a fan-in of zero and no dependent modules in the current snapshot, this module pulls in 13 collaborators spanning execution models (`execution_service.executor.models`), activity and event formatting components, repositories for agent and tenant configuration (`execution_service.repositories.agent_registry_repository`, `execution_service.repositories.tenant_config_repository`), and the broader temporal service abstraction (`services.temporal_service`). This fan-out pattern positions the module as a near-composition-root for the durable execution subsystem, integrating normalizers, presigned URL fetchers, and event builders into the workflow context. The absence of inbound dependencies suggests either incomplete wiring in the current dependency graph or a staged rollout where higher-level execution service routes have not yet been connected to the Temporal backend.

For file-level detail on the 12 implementations—including `activities.py`, `client.py`, `dag_utils.py`, and `errors.py`—consult the **Codebase Guide** entry for `src/execution_service/executor/temporal`.

_Domain hint: `Durable workflow orchestration for AI agent journey execution (multi-tenant, HITL-aware)`_

## Responsibility

Implements the Temporal-based durable execution backend for journey workflows in the execution service. It provides workflow definitions (`JourneyExecutionWorkflow`, `PlanningWorkflow`) that orchestrate DAG-based parallel step execution with dependency resolution, concurrency throttling, human-in-the-loop (HITL) approval gates, and real-time SSE event streaming. The module includes a Temporal client wrapper (`ExecutorTemporalClient`) for starting workflows and sending signals/queries with tenant isolation, an embedded worker manager (`EmbeddedTemporalWorker`) that runs per-tenant task queues in-process, activities for resolving agents and executing steps, and helper components for DAG manipulation, error classification, HITL coordination, tool execution, and streaming adaptation. This module is currently isolated in the dependency graph but is designed to be consumed by higher-level execution service components that require durable, resumable workflow execution.

## At a glance

| Dimension | Value |
|---|---|
| Files | 12 |
| Public surface | 15 symbol(s) |
| Collaborators | 13 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TemporalService`
- `TemporalClient`
- `ExecutorTemporalClient`
- `EmbeddedTemporalWorker`
- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `TemporalExecutionStreamHelper`
- `HITLHandler`
- `ToolExecutionHandler`
- `resolve_and_execute_step`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `ensure_sequential_deps`
- `classify_step_failure`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | Documentation file that describes the Temporal execution backend architecture for durable journey… | — |
| `src/execution_service/executor/temporal/__init__.py` | This file serves as the package entry point for the Temporal executor module, providing lazy-load… | `TemporalService`, `TemporalClient`, `StreamHelper`, … (+4) |
| `src/execution_service/executor/temporal/activities.py` | Defines Temporal activities for executing journey steps in the execution service, including resol… | `resolve_and_execute_step`, `_signal_tool_result`, `_get_or_create_signal_client`, … (+2) |
| `src/execution_service/executor/temporal/client.py` | Provides an executor-specific Temporal client for managing journey execution workflows, including… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | This file provides utilities for manipulating and validating directed acyclic graphs (DAGs) of ex… | `_extract_step_sort_key`, `ensure_sequential_deps`, `build_execution_dag`, … (+2) |
| `src/execution_service/executor/temporal/errors.py` | Provides error classification utilities for Temporal workflow execution, specifically determining… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | Manages human-in-the-loop (HITL) interactions within a Temporal workflow, including step selectio… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | Implements a Temporal workflow for managing planning lifecycles, handling state transitions (THIN… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | This file provides TemporalExecutionStreamHelper, which adapts Temporal workflow execution to SSE… | `TemporalExecutionStreamHelper` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | Orchestrates execution of individual workflow steps within Temporal, managing DAG dependencies, c… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | This file implements an embedded Temporal worker manager that runs within the ih-server process,… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | Defines the Temporal workflow orchestrating parallel execution of journey plans with DAG-based de… | `JourneyExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor__temporal.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
