# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module provides the Temporal-backed infrastructure underpinning durable execution of user journeys, exporting six symbols that serve as the primary integration points for journey orchestration: `JourneyStoreWorkflow`, `ExecutionServiceTemporalClient`, `ExecutionServiceWorker`, and three queue/namespace constants. With a fan-in of zero, this module has no internal dependents within the codebase yet maintains tight coupling to five collaborators—notably `services.temporal_service.client`, `execution_service.executor.normalizer`, `execution_service.executor.temporal.workflow`, `execution_service.executor.caller_token_store`, and the external `temporalio` SDK—indicating it acts as a boundary layer translating domain concerns into Temporal primitives. The workflow class provides durable state tracking for planning and execution phases, while the client exposes lifecycle operations (create, update, query, cancel, approve steps) and the worker manager handles per-tenant task queue provisioning.

Despite exposing a well-defined public surface, the zero fan-in reveals this module is either recently introduced or consumed exclusively through lazy-loaded entry points from `__init__.py`, a pattern that defers import costs but obscures static dependency visibility. The module's four files remain undegraded, and its collaborator list confirms it composes across both internal executor components and the centralized Temporal service client rather than reimplementing connectivity. For details on `journey_store_workflow.py`, `temporal_client.py`, `worker.py`, and the lazy-loading strategy in `__init__.py`, refer to the **Codebase Guide** entry for this module.

_Domain hint: `Workflow orchestration / durable execution of user journeys`_

## Responsibility

Provides the core Temporal-backed infrastructure for the execution service, defining the durable `JourneyStoreWorkflow` that tracks journey planning/execution state, a client (`ExecutionServiceTemporalClient`) for orchestrating journey and execution workflow lifecycle operations (create, update, query, cancel, approve steps), and a worker manager (`ExecutionServiceWorker`) that runs Temporal workers across per-tenant task queues. This module is isolated per the graph, exposing lazy-loaded entry points that other parts of the execution service consume to interact with Temporal.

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
| `src/execution_service/core/__init__.py` | This file serves as the core package initializer for the execution service, providing lazy-loaded… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | This file implements a Temporal-based durable workflow that serves as a centralized store for jou… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides a Temporal client for the Execution Service that manages journey store workflo… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | This file defines the ExecutionServiceWorker class which manages Temporal workers for the executi… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
