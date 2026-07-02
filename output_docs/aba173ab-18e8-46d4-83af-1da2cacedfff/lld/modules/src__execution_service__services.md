# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module serves as the service layer for journey lifecycle management, offering a single public interface—`JourneyStoreService`—that encapsulates create, update, cancel, and retrieve operations for journey state. This module delegates all persistence and orchestration concerns to `execution_service.core.temporal_client`, establishing a clear separation between service-layer logic and the underlying Temporal workflow backend. The sole file in this module, `journey_store.py`, implements the public surface without introducing additional internal abstractions.

Despite exposing a well-defined public surface, the substrate reveals zero fan-in and zero fan-out in the recorded module dependency graph, suggesting that either consumers call into `JourneyStoreService` through a composition root not captured at module granularity, or that this service layer has not yet been integrated into the broader execution service dependency structure. The single collaborator relationship with `temporal_client` keeps coupling focused, but the absence of dependent modules raises questions about how journey lifecycle operations reach production call sites. Engineers reviewing this code should verify whether the service is wired through a framework-level composition root or whether the dependency graph reflects an incomplete migration.

For file-level detail on `journey_store.py` and the implementation of `JourneyStoreService`, consult the Codebase Guide entry for `src/execution_service/services`.

_Domain hint: `workflow execution / journey orchestration`_

## Responsibility

Provides the service layer for journey lifecycle management within the execution service, exposing operations for creating, updating, cancelling, and retrieving journey state. Delegates persistence and orchestration to a Temporal workflow-based backend via `execution_service.core.temporal_client`. Currently isolated in the module dependency graph with no recorded fan-in or fan-out.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 1 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyStoreService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/journey_store.py` | Service layer for managing journey lifecycle operations including creation, updates, cancellation… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
