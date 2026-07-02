# Module — `src/execution_service/core` (LLD)

The `src/execution_service/core` module establishes the foundational orchestration primitives for durable journey execution, anchored on Temporal workflows and workers. It exports six symbols that together define namespace conventions (`EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`) and three central abstractions: `JourneyStoreWorkflow` for durable state persistence across journey lifecycle transitions, `ExecutionServiceTemporalClient` as the unified façade for creating and controlling both journey-store and execution workflows, and `ExecutionServiceWorker` which manages the Temporal workers that poll the journey-store and per-tenant execution task queues. This public surface creates a composition root for the execution service, funneling all workflow interaction through the temporal client and all worker lifecycle through the worker class.

Despite zero measured fan-in and fan-out at the module level, the substrate reveals five collaborators that `core` imports directly: the shared `services.temporal_service.client` for underlying Temporal connectivity, three sibling modules under `execution_service.executor` (`normalizer`, `temporal.workflow`, `caller_token_store`) that supply execution logic and token management, and the third-party `temporalio` SDK. This dependency pattern suggests that while `core` acts as a façade, it leans on adjacent executor modules for the actual workflow definitions it registers and the normalization steps it orchestrates, coupling the orchestration layer tightly to execution internals.

For the four files that implement these responsibilities and the details of how namespace constants and worker polling are wired together, consult the Codebase Guide entry for `src/execution_service/core`.

_Domain hint: `Durable workflow orchestration for journey planning and execution (Temporal-backed execution service)`_

## Responsibility

Provides the core Temporal-based orchestration primitives for the execution service, including the `JourneyStoreWorkflow` that durably stores journey state and lifecycle transitions, the `ExecutionServiceTemporalClient` which is the central façade for creating, querying, and controlling both journey-store and execution workflows, and the `ExecutionServiceWorker` which runs Temporal workers on the journey-store and per-tenant execution task queues. Together these define the namespace, task queue conventions (`EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, `JOURNEY_STORE_TASK_QUEUE`) and runtime plumbing that the rest of the execution service builds on.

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
| `src/execution_service/core/__init__.py` | This file serves as the initialization module for the execution service core, providing lazy impo… | `JourneyStoreWorkflow`, `EXECUTION_NAMESPACE`, `EXECUTION_TASK_QUEUE_PREFIX`, … (+3) |
| `src/execution_service/core/journey_store_workflow.py` | This file implements a Temporal workflow that serves as a durable state store for journeys, manag… | `JourneyStoreWorkflow`, `_external_journey_id` |
| `src/execution_service/core/temporal_client.py` | This file provides the ExecutionServiceTemporalClient class, which serves as the central client f… | `ExecutionServiceTemporalClient` |
| `src/execution_service/core/worker.py` | Implements ExecutionServiceWorker which manages Temporal workers for the execution service. It cr… | `ExecutionServiceWorker` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__core.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
