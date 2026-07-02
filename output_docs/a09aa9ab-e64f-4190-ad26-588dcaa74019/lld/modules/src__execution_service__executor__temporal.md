# Module — `src/execution_service/executor/temporal` (LLD)

The `src/execution_service/executor/temporal` module implements the Temporal-based durable execution backend, offering a distributed orchestration alternative to the in-process executor. It exposes two workflow definitions—`JourneyExecutionWorkflow` and `PlanningWorkflow`—alongside an `EmbeddedTemporalWorker` that spins up per-tenant task queues inside the ih-server process, and an `ExecutorTemporalClient` for starting workflows and issuing signals. Lazy loading via `__getattr__` defers heavy Temporal SDK imports until workflows are actually invoked, preventing startup cost during worker validation. The module's public surface includes DAG utilities (`build_execution_dag`, `detect_dag_cycle`, `ensure_sequential_deps`), activity helpers (`resolve_and_execute_step`, `classify_step_failure`), and handlers for HITL coordination (`HITLHandler`) and tool execution (`ToolExecutionHandler`).

Fan-in is zero: no other module depends on this execution backend, reflecting the pluggable architecture where consumers interact via `execution_service.executor.models` or `execution_service.app` composition roots. Fan-out reaches ten collaborators, including `services.temporal_service` for Temporal client access, `execution_service.executor.activity` and `execution_service.executor.normalizer` for step resolution, `execution_service.repositories.agent_registry_repository` and `execution_service.repositories.tenant_config_repository` for runtime metadata, and `helpers.event_builder` for SSE formatting. The `TemporalExecutionStreamHelper` generates SSE-compatible events, preserving API compatibility with the in-process executor's streaming interface.

Consult the **Codebase Guide** entry for `src/execution_service/executor/temporal` to see the twelve files implementing workflow definitions, activity functions, error classification, and DAG cycle detection.

_Domain hint: `Durable workflow orchestration for AI agent journey/plan execution (execution backend)`_

## Responsibility

Implements the Temporal-based execution backend for the execution service, providing durable, distributed workflow orchestration of journey plans and planning lifecycles. It defines Temporal workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`), activities that bridge to core agent execution logic (`resolve_and_execute_step`, `_signal_tool_result`, etc.), an embedded worker (`EmbeddedTemporalWorker`) that manages per-tenant task queues inside the ih-server process, and an executor-specific client (`ExecutorTemporalClient`) for starting workflows and sending signals/queries. It also provides supporting utilities for DAG construction and cycle detection, HITL (human-in-the-loop) coordination, tool execution with retries and concurrency control, error classification for retry decisions, and a streaming helper (`TemporalExecutionStreamHelper`) that emits SSE-format events so the Temporal backend can be swapped in as a drop-in replacement for the in-process executor. Lazy loading via `__getattr__` in `__init__.py` avoids importing heavy Temporal SDK dependencies during worker validation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 12 |
| Public surface | 13 symbol(s) |
| Collaborators | 13 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ExecutorTemporalClient`
- `TemporalExecutionStreamHelper`
- `EmbeddedTemporalWorker`
- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `HITLHandler`
- `ToolExecutionHandler`
- `resolve_and_execute_step`
- `classify_step_failure`
- `build_execution_dag`
- `detect_dag_cycle`
- `ensure_sequential_deps`
- `expand_selection_with_deps`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | Documentation file that describes the Temporal Execution Backend system, including its architectu… | — |
| `src/execution_service/executor/temporal/__init__.py` | This file serves as the main entry point for the temporal executor package, implementing lazy loa… | `__getattr__` |
| `src/execution_service/executor/temporal/activities.py` | Defines Temporal activity functions for executing agent steps, resolving agent metadata, fetching… | `resolve_and_execute_step`, `_signal_tool_result`, `_get_tenant_config`, … (+2) |
| `src/execution_service/executor/temporal/client.py` | Provides an executor-specific Temporal client that wraps the base TemporalClientWrapper to manage… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | This file provides utilities for manipulating and analyzing directed acyclic graphs (DAGs) of exe… | `_extract_step_sort_key`, `ensure_sequential_deps`, `build_execution_dag`, … (+2) |
| `src/execution_service/executor/temporal/errors.py` | Provides error classification utilities for Temporal workflow execution, specifically for determi… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | Manages human-in-the-loop (HITL) functionality in Temporal workflows, handling step selection, ap… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | Implements a Temporal workflow for managing a planning lifecycle with state transitions (THINKING… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | This file provides TemporalExecutionStreamHelper, a bridge class that executes plans via Temporal… | `TemporalExecutionStreamHelper`, `_parse_step_number` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | This file implements the ToolExecutionHandler class that manages step and tool execution within a… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | Provides an embedded Temporal worker manager that runs inside the ih-server process, handling dyn… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | Defines a Temporal workflow for durable, parallel execution of journey plans with step dependenci… | `JourneyExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor__temporal.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
