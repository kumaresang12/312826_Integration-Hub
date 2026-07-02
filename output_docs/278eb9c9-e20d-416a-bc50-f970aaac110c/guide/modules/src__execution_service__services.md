# Module — `src/execution_service/services`

_Domain hint: `Workflow/journey execution orchestration`_

## Responsibility

Provides the service layer for the execution_service, encapsulating journey lifecycle operations such as creation, updates, cancellation, and rerun, along with querying journey state, payloads, and step results. State management is delegated to Temporal workflows via a temporal client abstraction.

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/__init__.py` | This is an empty package initializer file for the execution_service.services module. It serves to… | — |
| `src/execution_service/services/journey_store.py` | Service layer for managing journey lifecycle operations (create, update, cancel, rerun) and query… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
