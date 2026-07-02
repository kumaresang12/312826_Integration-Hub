# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module functions as a service-layer facade, exposing a single public symbol: `JourneyStoreService`. This class orchestrates journey lifecycle operations—creation, updates, queries, and step-level control—by delegating persistence concerns to `execution_service.core.temporal_client`. The fan-in and fan-out both register as zero, indicating that no other module in the analyzed codebase currently imports from this module, and this module itself declares no dependencies on peer modules within the project graph. The sole external collaborator is the Temporal client, which handles workflow state.

This isolation represents either intentional encapsulation of execution concerns or an incomplete dependency trace; the service exists as a leaf module with outbound coupling only to the Temporal integration layer. The public surface is narrow—`JourneyStoreService` alone—which suggests a deliberate boundary around journey orchestration logic. Prospective consumers would interact exclusively through this service class, inheriting its dependency on the temporal client for side-effect persistence. The module contains two files: an `__init__.py` package marker and `journey_store.py`, which houses the service implementation.

For a complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `src/execution_service/services`.

_Domain hint: `Workflow/journey execution orchestration`_

## Responsibility

Provides service-layer facades for the execution_service, primarily exposing `JourneyStoreService` which manages journey lifecycle operations (create, update, query, and control of journeys and their execution steps) by delegating state persistence to a Temporal workflow client. Currently an isolated module with no known intra-project consumers or dependencies per the graph.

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
| `src/execution_service/services/__init__.py` | This is an initialization file for the services package within the execution_service module. It s… | — |
| `src/execution_service/services/journey_store.py` | This file implements a service layer for managing journey lifecycle operations, delegating all st… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
