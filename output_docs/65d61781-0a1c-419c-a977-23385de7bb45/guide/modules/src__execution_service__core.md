# Module — `src/execution_service/core`

_Domain hint: `Workflow orchestration / durable execution of user journeys`_

## Responsibility

Provides the core Temporal-backed infrastructure for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey planning/execution state, a client (`ExecutionServiceTemporalClient`) for orchestrating journey and execution workflow lifecycle operations (create, update, query, cancel, approve steps), and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers across per-tenant task queues. This module is isolated per the graph, exposing lazy-loaded entry points that other parts of the execution service consume to interact with Temporal.

## Public surface

- `JourneyStoreWorkflow`
- `ExecutionServiceTemporalClient`
- `ExecutionServiceWorker`
- `EXECUTION_NAMESPACE`
- `EXECUTION_TASK_QUEUE_PREFIX`
- `JOURNEY_STORE_TASK_QUEUE`

## Collaborators

- `services.temporal_service.client`
- `execution_service.executor.normalizer`
- `execution_service.executor.temporal.workflow`
- `execution_service.executor.caller_token_store`
- `temporalio`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/core/__init__.py` | This file serves as the core package initializer for the execution service, providing lazy-loaded… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | This file implements a Temporal-based durable workflow that serves as a centralized store for jou… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client for the Execution Service that manages journey store workflo… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | This file defines the ExecutionServiceWorker class which manages Temporal workers for the executi… | `ExecutionServiceWorker` |

---

See also: [Modules index](index.md) — every module in this run.
