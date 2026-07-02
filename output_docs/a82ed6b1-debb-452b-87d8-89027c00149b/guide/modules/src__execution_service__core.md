# Module — `src/execution_service/core`

_Domain hint: `Durable workflow orchestration for journey execution (Temporal-based)`_

## Responsibility

Provides the core Temporal integration layer for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey lifecycle state (planning, execution, step results, HITL), a `ExecutionServiceTemporalClient` wrapper that orchestrates journey and execution workflows (create/update/cancel, signals, queries, plan approval, state sync), and an `ExecutionServiceWorker` that spawns and manages Temporal workers on journey-store and per-tenant execution task queues. The package uses lazy `__getattr__` imports to keep the Temporal workflow sandbox import footprint minimal and deterministic. It appears isolated in the current graph but internally composes `execution_service.executor` components (normalizer, workflow, caller_token_store) and the shared `services.temporal_service.client`.

## Public surface

- `JourneyStoreWorkflow`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`

## Collaborators

- `execution_service.executor.normalizer`
- `execution_service.executor.temporal.workflow`
- `execution_service.executor.caller_token_store`
- `services.temporal_service.client`
- `temporalio`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/core/__init__.py` | This file serves as the core package initializer for the execution service, providing lazy import… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a durable Temporal workflow for managing journey lifecycle state, including planning,… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client wrapper for managing journey workflows and execution workflo… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Manages Temporal workers for the execution service, creating and coordinating workers on journey-… | `ExecutionServiceWorker` |

---

See also: [Modules index](index.md) — every module in this run.
