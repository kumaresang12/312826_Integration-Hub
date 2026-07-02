# Module — `src/execution_service/executor/temporal` (LLD)

The `src/execution_service/executor/temporal` module implements the composition root for the execution service's Temporal-backed orchestration layer, exposing two durable workflows—`JourneyExecutionWorkflow` and `PlanningWorkflow`—that drive multi-step agent journeys with DAG-based dependency resolution, human-in-the-loop gates, and concurrency limits. Its public surface spans the full integration stack: the `ExecutorTemporalClient` for tenant-isolated workflow starts and signals, `EmbeddedTemporalWorker` running in-process with per-tenant task queues, and `resolve_and_execute_step` activity bridging Temporal to the executor's step logic. This module fans out to ten collaborators across repositories (`agent_registry_repository`, `tenant_config_repository`), the executor layer (`executor.activity`, `executor.normalizer`, `executor.event_formatter`), and infrastructure (`services.temporal_service`, `helpers.event_builder`), yet carries zero fan-in—no other module depends on it, reflecting its role as the boundary between the execution service and Temporal's runtime.

The module bundles workflow control-flow (DAG utilities like `build_execution_dag`, `detect_dag_cycle`, `ensure_sequential_deps`), streaming adapters (`TemporalExecutionStreamHelper` for SSE bridging), and orchestration handlers (`HITLHandler`, `ToolExecutionHandler`) within twelve files, all non-degraded. Its responsibility—"durable, distributed workflow orchestration for journey plan execution and planning lifecycles"—anchors the execution service's concurrency, fault-tolerance, and approval semantics atop Temporal's primitives. For the file inventory and deeper exploration of DAG analysis, error classification, and workflow structure, consult the Codebase Guide entry for `src/execution_service/executor/temporal`.

_Domain hint: `Workflow orchestration for AI agent journey/plan execution with human-in-the-loop approvals`_

## Responsibility

Implements the Temporal-backed execution backend for the execution service, providing durable, distributed workflow orchestration for journey plan execution and planning lifecycles. This module composes a full Temporal integration: workflows (`JourneyExecutionWorkflow`, `PlanningWorkflow`) that manage step execution with concurrency limits, DAG-based dependency resolution, HITL gates, and approval flows; activities (`resolve_and_execute_step`) that bridge Temporal to the executor's step logic and tenant/agent resolution; a tenant-isolated client (`ExecutorTemporalClient`) for starting workflows and sending signals; an embedded worker (`EmbeddedTemporalWorker`) running in-process with per-tenant task queues; a streaming helper (`TemporalExecutionStreamHelper`) that bridges Temporal events to SSE; and supporting utilities for DAG analysis, error classification, HITL handling, and tool execution orchestration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 12 |
| Public surface | 13 symbol(s) |
| Collaborators | 13 |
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
- `ensure_sequential_deps`
- `build_execution_dag`
- `detect_dag_cycle`
- `expand_selection_with_deps`
- `classify_step_failure`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/executor/temporal/README.md` | Documentation file that describes the Temporal execution backend implementation, including its ar… | — |
| `src/execution_service/executor/temporal/__init__.py` | Provides a lazy-loading module interface for Temporal workflow execution components, deferring im… | `JourneyExecutionWorkflow`, `PlanningWorkflow`, `resolve_and_execute_step`, … (+4) |
| `src/execution_service/executor/temporal/activities.py` | Provides Temporal activities for executing workflow steps, resolving agents from metadata or regi… | `resolve_and_execute_step`, `_signal_tool_result`, `_get_or_create_signal_client`, … (+2) |
| `src/execution_service/executor/temporal/client.py` | Provides an executor-specific Temporal client that manages journey execution workflows with tenan… | `ExecutorTemporalClient` |
| `src/execution_service/executor/temporal/dag_utils.py` | Provides utilities for managing and analyzing execution DAGs (Directed Acyclic Graphs) for tempor… | `ensure_sequential_deps`, `build_execution_dag`, `detect_dag_cycle`, … (+1) |
| `src/execution_service/executor/temporal/errors.py` | Provides error classification utilities for Temporal workflow execution, specifically determining… | `classify_step_failure`, `_extract_http_status` |
| `src/execution_service/executor/temporal/hitl_handler.py` | This file implements HITLHandler, a class that manages all human-in-the-loop (HITL) interactions… | `HITLHandler` |
| `src/execution_service/executor/temporal/planning_workflow.py` | Implements a Temporal workflow for managing the lifecycle of planning operations, tracking workfl… | `PlanningWorkflow` |
| `src/execution_service/executor/temporal/stream_helper.py` | This file provides a helper class that bridges Temporal workflow execution with Server-Sent Event… | `TemporalExecutionStreamHelper`, `_parse_step_number` |
| `src/execution_service/executor/temporal/tool_execution_handler.py` | This file implements tool/step execution orchestration for Temporal workflows, providing concurre… | `ToolExecutionHandler`, `_sanitize_activity_id` |
| `src/execution_service/executor/temporal/worker.py` | Provides an embedded Temporal worker manager that runs inside the ih-server process, supporting p… | `EmbeddedTemporalWorker` |
| `src/execution_service/executor/temporal/workflow.py` | Implements a Temporal workflow for durable, parallel execution of journey plans with concurrency… | `JourneyExecutionWorkflow` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__executor__temporal.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
