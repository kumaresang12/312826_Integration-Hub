# Module — `src/execution_service/services`

_Domain hint: `workflow execution / journey orchestration`_

## Responsibility

Provides the service layer for journey lifecycle management within the execution service, exposing operations for creating, updating, cancelling, and retrieving journey state. Delegates persistence and orchestration to a Temporal workflow-based backend via `execution_service.core.temporal_client`. Currently isolated in the module dependency graph with no recorded fan-in or fan-out.

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/journey_store.py` | Service layer for managing journey lifecycle operations including creation, updates, cancellation… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
