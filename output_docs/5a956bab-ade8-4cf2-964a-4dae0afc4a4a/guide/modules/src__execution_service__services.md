# Module — `src/execution_service/services`

_Domain hint: `Workflow/journey execution orchestration (Temporal-backed)`_

## Responsibility

Provides a service layer for journey lifecycle management, exposing operations to create, update, cancel, and rerun journeys, as well as query journey/execution state and step results. Delegates the actual orchestration to a Temporal workflow client from `execution_service.core.temporal_client`. Currently isolated in the module dependency graph (no fan-in/fan-out recorded), suggesting it is either a newly introduced service layer or consumed via runtime wiring not captured statically.

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/journey_store.py` | This file provides a service layer for managing journey lifecycle operations (create, update, can… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
