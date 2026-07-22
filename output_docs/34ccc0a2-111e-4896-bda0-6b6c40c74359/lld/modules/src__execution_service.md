# Module — `src/execution_service` (LLD)

The `src/execution_service` module serves as the composition root for the workflow orchestration application, wiring together Temporal infrastructure, journey persistence, and HTTP routing. It exposes four public symbols—`get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, and `shutdown_execution_service`—that initialize the Temporal SDK client and worker, aggregate eight FastAPI routers (context, execute, health, input, journeys, planning, steps, stream), and manage the service lifecycle. This module has zero fan-in and zero fan-out at the module level, meaning no other top-level modules depend on it and it depends on no peer modules; all its collaborators are internal submodules within `execution_service` itself.

The public surface reflects a typical application entry-point pattern: bootstrap assembles the runtime (Temporal client via `execution_service.core.temporal_client`, worker via `execution_service.core.worker`, and routers from `execution_service.routers.*`), while shutdown tears it down cleanly. The `get_all_routers` symbol returns the aggregated FastAPI router collection for mounting by an ASGI server. The lack of external module dependencies indicates this is a standalone service package, though downstream deployment code will import `bootstrap_execution_service` to launch the application.

For file-level details, including the two files that implement this composition logic, consult the **Codebase Guide** entry for `src/execution_service`.

_Domain hint: `Workflow/journey execution orchestration (Temporal-backed execution service)`_

## Responsibility

Bootstraps and exposes the execution service as a runnable application module. It initializes the Temporal SDK client and worker, wires the journey store, aggregates all FastAPI routers (context, execute, health, input, journeys, planning, steps, stream), and manages the service's startup/shutdown lifecycle. Acts as the composition root that ties together core Temporal infrastructure, service-layer stores, and HTTP routing for downstream consumers to mount.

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
| `src/execution_service/__init__.py` | This file serves as the package initializer for the execution_service module. It is currently emp… | — |
| `src/execution_service/app.py` | This file is the main application module for the execution service. It bootstraps the service by… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
