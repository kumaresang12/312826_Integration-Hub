# Module — `src/execution_service/core`

_Domain hint: `Workflow orchestration / journey execution engine (Temporal-based)`_

## Responsibility

Provides the core Temporal-based infrastructure for the execution service, orchestrating durable journey state and workflow execution. It defines the `JourneyStoreWorkflow` for persisting per-journey planning data, execution progress, and human-in-the-loop approvals; the `ExecutionServiceTemporalClient` for managing journey lifecycles (creation, plan approval/rejection, execution start/pause/resume, step syncing) by bridging journey-store and execution workflows; and the `ExecutionServiceWorker` for running Temporal workers across default and tenant-specific task queues with sandboxed workflow runners. This module is isolated in the current graph (no fan-in or fan-out edges) and serves as a self-contained entry point exposing lazy-loaded exports.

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

See also: [Modules index](index.md) — every module in this run.
