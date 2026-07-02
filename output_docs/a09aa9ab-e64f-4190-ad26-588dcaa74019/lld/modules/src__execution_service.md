# Module — `src/execution_service` (LLD)

The `src/execution_service` module sits at the composition root of the execution service, exposing four bootstrap functions (`bootstrap_execution_service`, `shutdown_execution_service`, `get_shared_temporal_sdk_client`, `get_all_routers`) that wire the FastAPI application to its Temporal infrastructure and HTTP routers. With zero fan-in and zero fan-out at the module level, it functions as an isolated entry point—no other tracked modules depend on it or are depended upon by it—suggesting either deliberate service boundaries or incomplete graph coverage. Its primary responsibility is lifecycle management: it initializes the shared Temporal SDK client and worker via `execution_service.core.temporal_client` and `execution_service.core.worker`, then aggregates eight router collaborators (`execution_service.routers.health`, `journeys`, `steps`, `execute`, `stream`, `input`, `planning`, `context`) into a single HTTP surface.

This isolation pattern is typical for a microservice main module, where the composition root pulls in capability modules without exposing internal structure to sibling services. The public surface is minimal and procedural—callers invoke `bootstrap_execution_service` at startup and `shutdown_execution_service` on teardown, with `get_all_routers` providing the FastAPI route collection. The module's two files (`__init__.py` and `app.py`) encapsulate the orchestration logic without leaking implementation details, maintaining a clean boundary between service scaffolding and the execution domain logic handled by its ten collaborators.

For the file-level breakdown of `src/execution_service/__init__.py` and `app.py`, see the corresponding entry in the Codebase Guide.

_Domain hint: `Workflow/journey execution orchestration service (Temporal-based)`_

## Responsibility

Bootstraps and exposes the execution service as a FastAPI application. Initializes the shared Temporal SDK client and worker, wires up the journey store service, and aggregates all API routers (health, journeys, steps, execute, stream, input, planning, context) that expose the service's HTTP surface. Provides lifecycle hooks for startup and shutdown of the execution service infrastructure. This module is currently isolated in the dependency graph, indicating it functions as a standalone service entry point.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 4 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `get_shared_temporal_sdk_client`
- `get_all_routers`
- `bootstrap_execution_service`
- `shutdown_execution_service`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/__init__.py` | This is the execution service package initialization file. It serves as the entry point for the e… | — |
| `src/execution_service/app.py` | This file is the main application entry point for the execution service. It bootstraps the FastAP… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
