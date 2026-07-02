# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module carries the service-layer contract for journey lifecycle operations—creation, updates, cancellation, rerun, and querying of journey state and step results. It exports a single class, `JourneyStoreService`, as its public surface, positioning it as the orchestration boundary between higher-level request handlers and the underlying Temporal workflow engine. All state mutations and queries are delegated to `execution_service.core.temporal_client`, making this a thin coordination layer with no direct dependency on database or storage primitives.

Despite its clear responsibility, the module exhibits zero fan-in and zero fan-out within the codebase scan, indicating that `JourneyStoreService` is either invoked through dynamic dispatch, late-bound from configuration, or not yet integrated into the modules captured by the static dependency graph. This absence of static dependents suggests the service may be a recently introduced abstraction or consumed via a framework-level composition root not visible in this snapshot. The single collaborator relationship with `temporal_client` confirms that all workflow interactions flow through one adapter, reducing side-effect surface but concentrating coupling on that one client module.

For the complete file listing and implementation details within this module, refer to the **Codebase Guide** entry for `src/execution_service/services`.

_Domain hint: `Workflow/journey execution orchestration`_

## Responsibility

Provides the service layer for the execution_service, encapsulating journey lifecycle operations such as creation, updates, cancellation, and rerun, along with querying journey state, payloads, and step results. State management is delegated to Temporal workflows via a temporal client abstraction.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyStoreService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/__init__.py` | This is an empty package initializer file for the execution_service.services module. It serves to… | — |
| `src/execution_service/services/journey_store.py` | Service layer for managing journey lifecycle operations (create, update, cancel, rerun) and query… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
