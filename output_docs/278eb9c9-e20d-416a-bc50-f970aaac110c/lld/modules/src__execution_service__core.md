# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module anchors the execution service's durable orchestration layer, exposing `JourneyStoreWorkflow` as the single source of truth for a journey's lifecycle state—planning, approval, execution progress, and step results—and providing both a client facade (`ExecutionServiceTemporalClient`) for workflow management and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers across journey-store and tenant-specific execution task queues. Its public surface of six symbols (including namespace and queue name constants `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`) defines the contract for launching, signaling, and querying journey workflows. The module depends on five collaborators: `services.temporal_service.client` for the underlying Temporal connection, three `execution_service.executor` siblings (`normalizer`, `temporal.workflow`, `caller_token_store`) for execution logic, and the `temporalio` SDK itself. Lazy `__getattr__` imports in `__init__.py` isolate workflow code from heavy dependencies, maintaining Temporal's deterministic sandbox constraints.

Despite carrying central orchestration responsibilities, the module shows zero fan-in and zero fan-out in the dependency graph, suggesting it may be an entry point or composition root that other modules invoke via runtime discovery rather than static imports—a pattern consistent with Temporal worker registration. The four files inside (`__init__.py`, `journey_store_workflow.py`, `temporal_client.py`, `worker.py`) are all healthy, with no degraded markers. For the full file inventory and per-file purposes, consult the **Codebase Guide** entry for `src/execution_service/core`.

_Domain hint: `Journey execution orchestration / durable workflow state management`_

## Responsibility

Provides the core Temporal orchestration layer for the execution service, exposing a durable `JourneyStoreWorkflow` that acts as the centralized state store for a journey's full lifecycle (planning, approval, execution, step results), a client facade (`ExecutionServiceTemporalClient`) for managing and signaling journey/execution workflows, and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers for journey-store and tenant-specific execution task queues. The package uses lazy `__getattr__` imports to keep the workflow sandbox environment minimal and deterministic. The module is marked isolated in the graph, but internally it composes Temporal services and the execution_service.executor subsystem (normalizer, workflow, caller_token_store).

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
| `src/execution_service/core/__init__.py` | This file serves as the entry point for the execution_service.core package, providing lazy import… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | Implements a durable Temporal workflow that serves as the centralized state store for a journey's… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | Provides a Temporal client facade for managing journey lifecycle and execution workflows, includi… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | This file implements the ExecutionServiceWorker class, which manages Temporal workers for process… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
