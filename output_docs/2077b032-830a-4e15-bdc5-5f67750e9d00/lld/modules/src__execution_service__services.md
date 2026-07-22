# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module serves as the service layer for journey lifecycle management, exposing a single facade—`JourneyStoreService`—that abstracts Temporal workflow interactions for creating, updating, retrieving, canceling, and rerunning journeys. This module consolidates orchestration concerns behind a named boundary, reducing direct coupling to `execution_service.core.temporal_client` throughout the rest of the execution service. With a fan-in of zero and no dependent modules recorded, `JourneyStoreService` currently operates as an unused abstraction or is invoked through dynamic dispatch paths that the static analyzer cannot trace.

The public surface consists solely of `JourneyStoreService`, which delegates to the Temporal client for workflow state queries, step result retrieval, and plan step interrogation. The module declares one collaborator—`execution_service.core.temporal_client`—indicating a clean dependency on the lower-level client layer without transitive sprawl. The absence of degraded files and the single-file structure (`journey_store.py`) suggest a well-contained design, though the zero fan-in warrants investigation during review to confirm whether this service is genuinely invoked or remains vestigial scaffolding.

For the file-level breakdown and implementation details of `journey_store.py`, consult the **Codebase Guide** entry for `src/execution_service/services`.

_Domain hint: `Workflow/journey execution orchestration (Temporal-based)`_

## Responsibility

Provides the service layer for journey lifecycle management within the execution service, exposing a facade (`JourneyStoreService`) over the underlying Temporal client to create, update, retrieve, cancel, and rerun journeys, and to query execution state, step results, and plan steps.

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
| `src/execution_service/services/journey_store.py` | This file provides a service layer (JourneyStoreService) for managing journey lifecycle operation… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
