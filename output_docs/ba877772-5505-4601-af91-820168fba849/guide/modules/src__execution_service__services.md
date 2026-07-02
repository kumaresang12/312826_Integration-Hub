# Module — `src/execution_service/services`

_Domain hint: `Workflow/journey execution orchestration`_

## Responsibility

Provides the service layer for the execution service, encapsulating business logic for managing journey lifecycles. Currently exposes `JourneyStoreService`, which handles journey creation, updates, cancellation, reruns, and state/payload/step-result retrieval by persisting and querying state through Temporal workflows via a temporal client. This module appears isolated in the dependency graph (no direct fan-in/fan-out to other tracked modules).

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/__init__.py` | This is an empty or nearly-empty package initializer file for the execution_service.services modu… | — |
| `src/execution_service/services/journey_store.py` | This file provides a service layer for managing journey lifecycle operations (create, update, can… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
