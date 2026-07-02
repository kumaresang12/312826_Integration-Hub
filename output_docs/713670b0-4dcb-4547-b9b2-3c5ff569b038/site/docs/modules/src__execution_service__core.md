# Module — `src/execution_service/core`

_Domain hint: `Durable workflow orchestration for journey planning and execution (Temporal-backed execution service)`_

## Responsibility

Provides the core Temporal-based orchestration primitives for the execution service, including the `JourneyStoreWorkflow` that durably stores journey state and lifecycle transitions, the `ExecutionServiceTemporalClient` which is the central façade for creating, querying, and controlling both journey-store and execution workflows, and the `ExecutionServiceWorker` which runs Temporal workers on the journey-store and per-tenant execution task queues. Together these define the namespace, task queue conventions (`EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`) and runtime plumbing that the rest of the execution service builds on.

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
| `src/execution_service/core/__init__.py` | This file serves as the initialization module for the execution service core, providing lazy impo… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | This file implements a Temporal workflow that serves as a durable state store for journeys, manag… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides the ExecutionServiceTemporalClient class, which serves as the central client f… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Implements ExecutionServiceWorker which manages Temporal workers for the execution service. It cr… | `ExecutionServiceWorker` |

---

See also: [Modules index](index.md) — every module in this run.
