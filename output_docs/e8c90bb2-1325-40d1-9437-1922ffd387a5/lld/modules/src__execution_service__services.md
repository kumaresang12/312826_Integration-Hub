# Module — `src/execution_service/services` (LLD)

The `src/execution_service/services` module provides the service layer for execution_service, encapsulating business operations related to journey lifecycle management through its sole exported facade, `JourneyStoreService`. This class wraps the `execution_service.core.temporal_client` collaborator, offering methods to create, update, retrieve, cancel, and rerun journeys, plus query execution state, step results, and plan steps. The module's public surface is deliberately narrow—one class—reflecting a classic facade pattern that shields callers from Temporal workflow client details.

A notable anomaly in the dependency graph is that this module shows zero fan-in and zero fan-out at the module level, despite the substrate confirming a collaborator relationship with `temporal_client`. This suggests `JourneyStoreService` is consumed via dynamic wiring (dependency injection, registry lookup, or runtime instantiation) rather than static import chains captured by the analyzer. For a reader navigating the codebase, this means discovering call sites will require searching for string references or container configuration rather than following import edges.

The module comprises two files: the package marker `__init__.py` and the implementation `journey_store.py`. Both are well-formed with no degraded summaries. For the complete file listing and per-file purpose statements, consult the **Codebase Guide** entry for `src/execution_service/services`.

_Domain hint: `Workflow/journey execution orchestration (Temporal-based)`_

## Responsibility

Provides the service layer for the execution_service, encapsulating business operations related to journey lifecycle management. It exposes a facade (`JourneyStoreService`) over the underlying Temporal workflow client, offering methods to create, update, retrieve, cancel, and rerun journeys, plus query execution state, step results, and plan steps. This module is currently isolated in the dependency graph, suggesting it is either newly introduced or consumed via dynamic wiring rather than direct imports.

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
| `src/execution_service/services/__init__.py` | This is an empty __init__.py file that marks the 'services' directory as a Python package, allowi… | — |
| `src/execution_service/services/journey_store.py` | This file provides a service layer (JourneyStoreService) for managing journey lifecycle operation… | `JourneyStoreService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__services.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
