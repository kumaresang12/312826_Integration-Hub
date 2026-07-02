# Module — `src/execution_service` (LLD)

The `src/execution_service` module serves as the composition root for a FastAPI-based microservice that orchestrates workflow execution through Temporal. Its public surface—`bootstrap_execution_service`, `shutdown_execution_service`, `get_shared_temporal_sdk_client`, and `get_all_routers`—exposes lifecycle hooks and dependency factories that wire together eight router modules (context, execute, health, input, journeys, planning, steps, stream) and two core collaborators (`execution_service.core.temporal_client`, `execution_service.core.worker`). The aggregation of routers and the startup/teardown of Temporal workers happen in `app.py`, which acts as the sole entry point with zero fan-in from external modules and zero fan-out to modules outside the `execution_service` tree.

Notably, this module reports no cross-module dependencies or dependents in the broader graph, suggesting either that it runs as a standalone service or that its integration points live in infrastructure not yet captured by the static analysis. The collaborator list is strictly intra-package, reinforcing tight cohesion within `execution_service` but raising the question of how external callers discover and invoke these routers at runtime. The public surface is minimal and purpose-built: three functions manage service lifecycle and one function aggregates routing logic, keeping side-effect surfaces localized to the bootstrap phase.

For file-level details and the full enumeration of `src/execution_service` contents, consult the **Codebase Guide** entry for this module, which catalogs both `__init__.py` and `app.py`.

_Domain hint: `Workflow execution orchestration (Temporal-based journey/workflow execution service)`_

## Responsibility

Bootstraps and manages the lifecycle of the execution service, a FastAPI-based microservice that orchestrates workflow execution via Temporal. The `app.py` module initializes the shared Temporal SDK client and workers on the execution namespace, starts the journey store services, aggregates and registers all API routers (context, execute, health, input, journeys, planning, steps, stream), and handles graceful startup and shutdown. This module operates as a self-contained service entry point with no cross-module graph dependencies reported.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 4 symbol(s) |
| Collaborators | 12 |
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
| `src/execution_service/__init__.py` | This is an empty initialization file for the execution_service package. It serves to mark the dir… | — |
| `src/execution_service/app.py` | Entry point and bootstrap module for the execution service. Initializes Temporal client and worke… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
