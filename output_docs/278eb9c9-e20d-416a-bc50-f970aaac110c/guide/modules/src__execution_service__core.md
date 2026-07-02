# Module — `src/execution_service/core`

_Domain hint: `Journey execution orchestration / durable workflow state management`_

## Responsibility

Provides the core Temporal orchestration layer for the execution service, exposing a durable `JourneyStoreWorkflow` that acts as the centralized state store for a journey's full lifecycle (planning, approval, execution, step results), a client facade (`ExecutionServiceTemporalClient`) for managing and signaling journey/execution workflows, and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers for journey-store and tenant-specific execution task queues. The package uses lazy `__getattr__` imports to keep the workflow sandbox environment minimal and deterministic. The module is marked isolated in the graph, but internally it composes Temporal services and the execution_service.executor subsystem (normalizer, workflow, caller_token_store).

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
| `src/execution_service/core/__init__.py` | This file serves as the entry point for the execution_service.core package, providing lazy import… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a durable Temporal workflow that serves as the centralized state store for a journey's… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | Provides a Temporal client facade for managing journey lifecycle and execution workflows, includi… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | This file implements the ExecutionServiceWorker class, which manages Temporal workers for process… | `ExecutionServiceWorker` |

---

See also: [Modules index](index.md) — every module in this run.
