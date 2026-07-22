# Module — `src/execution_service/services`

_Domain hint: `Workflow/journey execution orchestration (Temporal-based)`_

## Responsibility

Provides the service layer for journey lifecycle management within the execution service, exposing a facade (`JourneyStoreService`) over the underlying Temporal client to create, update, retrieve, cancel, and rerun journeys, and to query execution state, step results, and plan steps.

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/journey_store.py` | This file provides a service layer (JourneyStoreService) for managing journey lifecycle operation… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
