# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module serves as the Temporal integration layer for durable workflow orchestration, exposing `JourneyStoreWorkflow` to track journey lifecycle state (planning, execution, step results, HITL transitions), `ExecutionServiceTemporalClient` to orchestrate journey and execution workflows (create, update, cancel, signals, queries, plan approval), and `ExecutionServiceWorker` to spawn and manage workers on journey-store and per-tenant execution task queues. The module declares a public surface of six symbols—three classes and three constant names (`EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`)—and depends on five collaborators: three sibling packages within `execution_service.executor` (`normalizer`, `temporal.workflow`, `caller_token_store`), the shared `services.temporal_service.client`, and the `temporalio` SDK itself. The `__init__.py` employs lazy `__getattr__` imports to keep the Temporal workflow sandbox deterministic and minimize the import footprint during workflow replay.

Despite its central role, the substrate shows zero fan-in and zero fan-out, meaning no other module in the current dependency graph imports from `core` and `core` does not import from other modules at the top level—its collaborators are resolved dynamically or the graph capture missed runtime wiring. This isolation may indicate that the module acts as a composition root instantiated by a service entry point outside the analyzed tree, or that the dependency edges have not yet been recorded. The four non-degraded files (`__init__.py`, `journey_store_workflow.py`, `temporal_client.py`, `worker.py`) together implement the durable orchestration surface; for file-level details and individual responsibilities, consult the **Codebase Guide** entry for `src/execution_service/core`.

_Domain hint: `Durable workflow orchestration for journey execution (Temporal-based)`_

## Responsibility

Provides the core Temporal integration layer for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey lifecycle state (planning, execution, step results, HITL), a `ExecutionServiceTemporalClient` wrapper that orchestrates journey and execution workflows (create/update/cancel, signals, queries, plan approval, state sync), and an `ExecutionServiceWorker` that spawns and manages Temporal workers on journey-store and per-tenant execution task queues. The package uses lazy `__getattr__` imports to keep the Temporal workflow sandbox import footprint minimal and deterministic. It appears isolated in the current graph but internally composes `execution_service.executor` components (normalizer, workflow, caller_token_store) and the shared `services.temporal_service.client`.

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
| `src/execution_service/core/__init__.py` | This file serves as the core package initializer for the execution service, providing lazy import… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a durable Temporal workflow for managing journey lifecycle state, including planning,… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client wrapper for managing journey workflows and execution workflo… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Manages Temporal workers for the execution service, creating and coordinating workers on journey-… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
