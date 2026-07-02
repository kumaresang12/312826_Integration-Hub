# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module serves as the service layer for journey lifecycle management, exposing a single public symbol: `JourneyStoreService`. This class encapsulates business logic for creating, updating, cancelling, and rerunning journeys, as well as retrieving their state, payloads, and step results by delegating persistence and queries to Temporal workflows via `execution_service.core.temporal_client`. With only one collaborator and no tracked fan-in or fan-out to other modules, this module appears isolated in the dependency graph—a pattern that suggests either a nascent subsystem boundary or a leaf-like role in the execution service's layering.

The public surface is deliberately narrow, concentrating orchestration responsibility in `JourneyStoreService` rather than scattering it across multiple facades. The module contains just two files: the initializer and `journey_store.py`, which houses the service implementation. No files are flagged as degraded, indicating stable internal structure at this snapshot. The isolation (zero fan-in from tracked modules) implies that either callers live outside the tracked module set or the service is invoked through an untracked entry point—worth confirming during onboarding to understand how requests reach this layer.

For the full file inventory and per-file purposes within `src/execution_service/services`, consult the Codebase Guide entry for this module.

_Domain hint: `Workflow/journey execution orchestration`_

## Responsibility

Provides the service layer for the execution service, encapsulating business logic for managing journey lifecycles. Currently exposes `JourneyStoreService`, which handles journey creation, updates, cancellation, reruns, and state/payload/step-result retrieval by persisting and querying state through Temporal workflows via a temporal client. This module appears isolated in the dependency graph (no direct fan-in/fan-out to other tracked modules).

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
| `src/execution_service/services/__init__.py` | This is an empty or nearly-empty package initializer file for the execution_service.services modu… | — |
| `src/execution_service/services/journey_store.py` | This file provides a service layer for managing journey lifecycle operations (create, update, can… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
