# Module — `src/execution_service/executor/temporal` (LLD)

The `src/execution_service/executor/temporal` module implements the Temporal-backed execution backend, providing durable orchestration for multi-step journey plans and planning sessions. It exports two primary workflows—`JourneyExecutionWorkflow` for step execution and `PlanningWorkflow` for plan lifecycle management—alongside supporting activities like `resolve_and_execute_step` and domain-specific handlers (`HITLHandler` for human-in-the-loop approvals, `ToolExecutionHandler` for tool execution with concurrency and retries). With a fan-in of zero, no other module depends on this surface; it sits at the orchestration layer, calling down into `execution_service.executor.activity`, `execution_service.repositories.agent_registry_repository`, and `services.temporal_service` to execute steps and manage agent metadata.

The public surface exposes an `ExecutorTemporalClient` that wraps workflow starts, signals, and queries, plus a `TemporalExecutionStreamHelper` that bridges Temporal events to SSE streams for real-time updates. An `EmbeddedTemporalWorker` runs per-tenant task queues in-process, avoiding the need for separate worker deployments. DAG utilities (`build_execution_dag`, `detect_dag_cycle`, `ensure_sequential_deps`) enforce dependency constraints, while `classify_step_failure` in `errors.py` determines retryability of failures. The module also depends on normalizer and event-formatting collaborators to shape workflow inputs and outputs.

For the full file-level breakdown, including the lazy-loading `__init__.py` that avoids importing the Temporal SDK during worker validation, see the Codebase Guide entry for `src/execution_service/executor/temporal`.

_Domain hint: `Durable workflow orchestration for agent-based journey/plan execution with human-in-the-loop controls`_

## Responsibility

Implements the Temporal-backed execution backend for the execution service, providing durable orchestration of journey plans and planning sessions across containers. The module defines two core Temporal workflows (`JourneyExecutionWorkflow` for step execution and `PlanningWorkflow` for plan lifecycle), supporting activities (`resolve_and_execute_step`), and handlers for human-in-the-loop approvals (`HITLHandler`), tool/step execution with concurrency and retries (`ToolExecutionHandler`), and DAG dependency resolution (`dag_utils`). It exposes a domain-specific `ExecutorTemporalClient` for starting workflows and sending signals/queries, a `TemporalExecutionStreamHelper` that bridges workflow events to SSE streams, and an `EmbeddedTemporalWorker` that runs per-tenant task queues in-process. Error classification (`errors.py`) determines retryability of step failures. Package-level lazy loading via `__init__.py` avoids importing Temporal SDK during worker validation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 12 |
| Public surface | 13 symbol(s) |
| Collaborators | 12 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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
- `ensure_sequential_deps`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | README documentation describing the Temporal execution backend for the execution service, coverin… | — |
| `src/execution_service/executor/temporal/__init__.py` | This file serves as the package initialization for the Temporal executor module, implementing laz… | `JourneyExecutionWorkflow`, `PlanningWorkflow`, `resolve_and_execute_step`, … (+4) |
| `src/execution_service/executor/temporal/activities.py` | Defines Temporal activities for executing agent steps, including resolving agent metadata, fetchi… | `resolve_and_execute_step`, `_signal_tool_result`, `_resolve_agent_from_metadata`, … (+2) |
| `src/execution_service/executor/temporal/client.py` | This file provides an executor-specific Temporal client that wraps the generic Temporal service c… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | This file provides utilities for managing and validating Directed Acyclic Graphs (DAGs) of execut… | `_extract_step_sort_key`, `ensure_sequential_deps`, `build_execution_dag`, … (+2) |
| `src/execution_service/executor/temporal/errors.py` | Provides error classification utilities for Temporal workflow execution, determining whether step… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | This file implements the HITLHandler class which manages all human-in-the-loop (HITL) interaction… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | This file implements a Temporal workflow class for managing durable planning state across contain… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | This file provides TemporalExecutionStreamHelper, which bridges Temporal workflow execution to Se… | `TemporalExecutionStreamHelper`, `_parse_step_number` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | Provides the ToolExecutionHandler class responsible for executing workflow steps (tools/agents) w… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | Manages embedded Temporal workers within the ih-server process, handling per-tenant task queue is… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | Defines a Temporal workflow that orchestrates journey plan execution with parallel step processin… | `JourneyExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor__temporal.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
