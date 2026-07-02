# Module — `src/execution_service/executor/temporal` (LLD)

The `src/execution_service/executor/temporal` module implements the durable orchestration backend for agent-driven journeys and plans, surfacing two primary workflows—`JourneyExecutionWorkflow` and `PlanningWorkflow`—alongside the `resolve_and_execute_step` activity that coordinates agent tooling with DAG-based dependency resolution and human-in-the-loop approval gates. Its public surface of 14 symbols includes `ExecutorTemporalClient` for starting and signaling workflows, `TemporalExecutionStreamHelper` for bridging workflow state to server-sent events, and `EmbeddedTemporalWorker` for spawning per-tenant workers. The module achieves complete isolation in the dependency graph: fan-in and fan-out are both zero, meaning no other module depends on it and it publishes no downstream contracts, yet it collaborates with 11 internal modules—among them `execution_service.executor.activity` for step resolution, `execution_service.repositories.agent_registry_repository` for tenant configuration, and `services.temporal_service` for workflow client primitives.

This isolation makes the module a substitutable execution backend, encapsulating all Temporal-specific concerns—retry classification via `classify_step_failure`, DAG cycle detection via `detect_dag_cycle`, and HITL signal routing through `HITLHandler` and `ToolExecutionHandler`—behind the executor API. The twelve files inside span workflow definitions, activity functions, client wrappers, error classification, DAG utilities, and embedded worker lifecycle management, all documented in the module's own README. For the complete file inventory and per-file purpose statements, see the **Codebase Guide** entry for `src/execution_service/executor/temporal`.

_Domain hint: `Durable workflow orchestration for agent-driven journey/plan execution with human-in-the-loop approvals`_

## Responsibility

Implements the Temporal-based execution backend for journey/plan orchestration in the execution service. It defines durable Temporal workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) and their supporting activities (`resolve_and_execute_step`) for executing agent steps with DAG-based dependency resolution, parallel execution with throttling, retry logic, and human-in-the-loop (HITL) gates for step selection and approval. It provides a client (`ExecutorTemporalClient`) for starting/querying/signaling workflows, an SSE streaming bridge (`TemporalExecutionStreamHelper`), and an embedded per-tenant worker (`EmbeddedTemporalWorker`). Internal helpers cover DAG utilities, error classification for retryability, HITL signal handling, and tool execution orchestration. This module is self-contained (isolated in the dependency graph) and encapsulates all Temporal-specific concerns behind the executor API.

## At a glance

| Dimension | Value |
|---|---|
| Files | 12 |
| Public surface | 14 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyExecutionWorkflow`
- `PlanningWorkflow`
- `resolve_and_execute_step`
- `ExecutorTemporalClient`
- `TemporalClientWrapper`
- `TemporalExecutionStreamHelper`
- `EmbeddedTemporalWorker`
- `HITLHandler`
- `ToolExecutionHandler`
- `classify_step_failure`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `ensure_sequential_deps`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | This is a comprehensive README documentation file that describes the Temporal execution backend i… | — |
| `src/execution_service/executor/temporal/__init__.py` | Provides a lazy-loading initialization module for the temporal executor package, deferring import… | `JourneyExecutionWorkflow`, `PlanningWorkflow`, `resolve_and_execute_step`, … (+4) |
| `src/execution_service/executor/temporal/activities.py` | Defines Temporal activity functions for executing agent steps in workflows, including resolving a… | `resolve_and_execute_step`, `_signal_tool_result`, `_get_or_create_signal_client`, … (+2) |
| `src/execution_service/executor/temporal/client.py` | ExecutorTemporalClient provides a high-level client interface for managing journey execution work… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | Provides utilities for DAG (directed acyclic graph) manipulation and analysis for step execution… | `_extract_step_sort_key`, `ensure_sequential_deps`, `build_execution_dag`, … (+2) |
| `src/execution_service/executor/temporal/errors.py` | This file provides error classification utilities for Temporal workflow execution, specifically d… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | This file implements a HITLHandler class responsible for managing human-in-the-loop (HITL) intera… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | Defines a Temporal workflow for managing durable planning state across containers, supporting sta… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | Provides the TemporalExecutionStreamHelper class that bridges Temporal workflow execution to SSE… | `TemporalExecutionStreamHelper`, `_parse_step_number` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | Orchestrates tool/step execution within Temporal workflows, managing DAG dependencies, concurrenc… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | Manages embedded Temporal workers within the ih-server process, providing per-tenant task queue i… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | This file implements a Temporal workflow for executing journey plans with step-by-step orchestrat… | `JourneyExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor__temporal.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
