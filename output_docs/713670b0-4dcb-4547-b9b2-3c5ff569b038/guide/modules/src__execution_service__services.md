# Module — `src/execution_service/services`

_Domain hint: `Workflow/journey execution orchestration`_

## Responsibility

Provides service-layer facades for the execution_service, primarily exposing `JourneyStoreService` which manages journey lifecycle operations (create, update, query, and control of journeys and their execution steps) by delegating state persistence to a Temporal workflow client. Currently an isolated module with no known intra-project consumers or dependencies per the graph.

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/__init__.py` | This is an initialization file for the services package within the execution_service module. It s… | — |
| `src/execution_service/services/journey_store.py` | This file implements a service layer for managing journey lifecycle operations, delegating all st… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
