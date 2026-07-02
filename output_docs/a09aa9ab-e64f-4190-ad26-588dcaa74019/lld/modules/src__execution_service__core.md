# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module serves as the composition root for Temporal-based orchestration, exposing six public symbols that anchor the execution service's durable workflow layer: `JourneyStoreWorkflow` (the central lifecycle workflow), `ExecutionServiceTemporalClient` (a client facade for managing journey and execution workflows), `ExecutionServiceWorker` (the worker manager for sandboxed Temporal workers), and three queue/namespace constants (`EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`). With zero fan-in and zero fan-out in the module graph, this module depends on five collaborators—`services.temporal_service.client`, `execution_service.executor.normalizer`, `execution_service.executor.temporal.workflow`, `execution_service.executor.caller_token_store`, and the external `temporalio` SDK—but no other modules declare a dependency on it, suggesting its consumers likely import it via indirect service boundaries or dynamic configuration rather than static module coupling.

The module's `__init__.py` implements lazy loading to preserve Temporal workflow sandbox determinism, deferring heavyweight imports until explicitly requested. This design choice isolates the workflow definition (`journey_store_workflow.py`) from side-effect surfaces in the client and worker classes, a critical constraint when running workflows in a deterministic replay environment. The four files inside—covering initialization, the journey store workflow, the client facade, and the worker orchestrator—balance separation of concerns with the need for a single cohesive surface for external callers managing journey planning, approval, execution, and step result tracking.

For the complete file inventory and line-level purpose statements within this module, consult the **Codebase Guide** entry for `src/execution_service/core`.

_Domain hint: `Workflow orchestration / durable execution for journey planning and execution`_

## Responsibility

Provides the core Temporal-based orchestration layer for the Execution Service, hosting the `JourneyStoreWorkflow` (a durable workflow tracking journey lifecycle from planning through approval to execution and step results), a client facade (`ExecutionServiceTemporalClient`) for managing journey and execution workflows including lifecycle and control operations, and a worker manager (`ExecutionServiceWorker`) that runs sandboxed workers across journey store and per-tenant execution task queues. Uses lazy loading in `__init__.py` to keep the Temporal workflow sandbox deterministic and minimal.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 6 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyStoreWorkflow`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/core/__init__.py` | This file serves as the package initializer for execution_service.core, implementing lazy loading… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | This file implements a Temporal workflow that serves as a durable journey store, maintaining the… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | Provides a Temporal client facade for the Execution Service that manages journey store workflows… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Implements the ExecutionServiceWorker class which manages and orchestrates Temporal workers for t… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
