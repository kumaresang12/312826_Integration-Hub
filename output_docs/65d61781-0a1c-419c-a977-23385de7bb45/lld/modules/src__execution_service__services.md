# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module sits at the boundary between external callers and the Temporal-backed orchestration core, exposing a single public surface: `JourneyStoreService`. This service layer handles the full lifecycle of journeys—creation, updates, cancellation, reruns—and queries for execution state and step results, delegating all workflow orchestration to `execution_service.core.temporal_client`. The design keeps business operations distinct from the Temporal protocol details, letting callers interact with journeys without knowledge of the underlying workflow engine.

Despite the clean public surface, the module registers zero fan-in and zero fan-out in the static dependency graph, which signals that consumers reach `JourneyStoreService` via runtime wiring (dependency injection, dynamic imports, or HTTP/RPC dispatch) rather than direct Python imports. This runtime-only coupling makes the service harder to discover during code navigation and obscures its actual usage footprint. A reader tracing backward from a journey operation will need to inspect application bootstrap or routing configuration to identify where this service is instantiated and who calls it.

For the files, symbols, and internal structure of this module, see the **Codebase Guide** entry for `src/execution_service/services`.

_Domain hint: `Workflow/journey execution orchestration (Temporal-backed)`_

## Responsibility

Provides a service layer for journey lifecycle management, exposing operations to create, update, cancel, and rerun journeys, as well as query journey/execution state and step results. Delegates the actual orchestration to a Temporal workflow client from `execution_service.core.temporal_client`. Currently isolated in the module dependency graph (no fan-in/fan-out recorded), suggesting it is either a newly introduced service layer or consumed via runtime wiring not captured statically.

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
| `src/execution_service/services/journey_store.py` | This file provides a service layer for managing journey lifecycle operations (create, update, can… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
