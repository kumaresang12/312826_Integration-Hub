# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module carries the Temporal-based infrastructure for durable workflow orchestration, exposing `JourneyStoreWorkflow` for persisting per-journey planning state and execution progress, `ExecutionServiceTemporalClient` for lifecycle management (creation, approval, start/pause/resume, step syncing), and `ExecutionServiceWorker` for running workers across default and tenant-specific task queues. With a public surface of six symbols—including `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, and `JOURNEY_STORE_TASK_QUEUE`—it defines the foundational contracts for journey execution. The module's four files implement lazy-loaded exports via `__init__.py`, the state-holding workflow, the client bridge, and the sandboxed worker runner.

Notably, this module shows zero fan-in and zero fan-out in the current dependency graph, indicating it is either a composition root awaiting wiring to the rest of the system or an orphaned island not yet integrated with sibling modules. No collaborators appear in the substrate, which means higher-level orchestration or service entry points—such as an API layer or scheduler—are defined elsewhere or pending. This isolation simplifies reasoning about the Temporal machinery but signals that clients needing to trigger or query journeys must discover this module's surface through documentation rather than import edges.

For the complete file inventory and line-level details, see the **Codebase Guide** entry for `src/execution_service/core`, which enumerates `journey_store_workflow.py`, `temporal_client.py`, `worker.py`, and the lazy-loading entry point.

_Domain hint: `Workflow orchestration / journey execution engine (Temporal-based)`_

## Responsibility

Provides the core Temporal-based infrastructure for the execution service, orchestrating durable journey state and workflow execution. It defines the `JourneyStoreWorkflow` for persisting per-journey planning data, execution progress, and human-in-the-loop approvals; the `ExecutionServiceTemporalClient` for managing journey lifecycles (creation, plan approval/rejection, execution start/pause/resume, step syncing) by bridging journey-store and execution workflows; and the `ExecutionServiceWorker` for running Temporal workers across default and tenant-specific task queues with sandboxed workflow runners. This module is isolated in the current graph (no fan-in or fan-out edges) and serves as a self-contained entry point exposing lazy-loaded exports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyStoreWorkflow`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/core/__init__.py` | Serves as the core module entry point for the execution service, providing lazy-loaded exports of… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a Temporal workflow that maintains durable state for journey execution, including plan… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client wrapper for managing journey lifecycles, coordinating betwee… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | This file implements the ExecutionServiceWorker class, which manages Temporal workers for process… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
