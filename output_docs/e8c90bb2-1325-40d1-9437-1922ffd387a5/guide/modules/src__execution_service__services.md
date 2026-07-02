# Module — `src/execution_service/services`

_Domain hint: `Workflow/journey execution orchestration (Temporal-based)`_

## Responsibility

Provides the service layer for the execution_service, encapsulating business operations related to journey lifecycle management. It exposes a facade (`JourneyStoreService`) over the underlying Temporal workflow client, offering methods to create, update, retrieve, cancel, and rerun journeys, plus query execution state, step results, and plan steps. This module is currently isolated in the dependency graph, suggesting it is either newly introduced or consumed via dynamic wiring rather than direct imports.

## Public surface

- `JourneyStoreService`

## Collaborators

- `execution_service.core.temporal_client`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/services/__init__.py` | This is an empty __init__.py file that marks the 'services' directory as a Python package, allowi… | — |
| `src/execution_service/services/journey_store.py` | This file provides a service layer (JourneyStoreService) for managing journey lifecycle operation… | `JourneyStoreService` |

---

See also: [Modules index](index.md) — every module in this run.
