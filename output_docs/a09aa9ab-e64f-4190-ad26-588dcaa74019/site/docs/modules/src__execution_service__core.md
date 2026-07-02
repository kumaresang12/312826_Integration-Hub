# Module — `src/execution_service/core`

_Domain hint: `Workflow orchestration / durable execution for journey planning and execution`_

## Responsibility

Provides the core Temporal-based orchestration layer for the Execution Service, hosting the `JourneyStoreWorkflow` (a durable workflow tracking journey lifecycle from planning through approval to execution and step results), a client facade (`ExecutionServiceTemporalClient`) for managing journey and execution workflows including lifecycle and control operations, and a worker manager (`ExecutionServiceWorker`) that runs sandboxed workers across journey store and per-tenant execution task queues. Uses lazy loading in `__init__.py` to keep the Temporal workflow sandbox deterministic and minimal.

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
| `src/execution_service/core/__init__.py` | This file serves as the package initializer for execution_service.core, implementing lazy loading… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | This file implements a Temporal workflow that serves as a durable journey store, maintaining the… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | Provides a Temporal client facade for the Execution Service that manages journey store workflows… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Implements the ExecutionServiceWorker class which manages and orchestrates Temporal workers for t… | `ExecutionServiceWorker` |

---

See also: [Modules index](index.md) — every module in this run.
