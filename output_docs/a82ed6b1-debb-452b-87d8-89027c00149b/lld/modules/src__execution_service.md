# Module — `src/execution_service` (LLD)

The `src/execution_service` module is the composition root for the Temporal-based workflow orchestration service, exporting four bootstrap functions (`get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, `shutdown_execution_service`) that external hosts invoke to instantiate and tear down the service. It wires together eight FastAPI router sub-modules—context, execute, health, input, journeys, planning, steps, and stream—with Temporal SDK clients and workers from `execution_service.core.temporal_client` and `execution_service.core.worker`, managing the full lifecycle of journey storage connections and workflow execution infrastructure. With zero fan-in and zero fan-out to peer modules, this module sits at the top of the execution service's internal hierarchy, depending on ten internal collaborators but itself depended upon by no other module in the tracked codebase.

The public surface is deliberately narrow: callers obtain a shared Temporal client, collect all routers for FastAPI integration, then invoke `bootstrap_execution_service` to initialize workers and storage, and `shutdown_execution_service` to release resources on termination. This design centralizes side-effect sequencing—Temporal client initialization, worker startup, journey store connection establishment—in a single entry point, keeping downstream routers and core logic free of infrastructure plumbing. The two files in the module (`__init__.py` and `app.py`) encapsulate this orchestration without leaking implementation details to the rest of the system.

For the complete file inventory and per-file responsibilities within `src/execution_service`, consult the Codebase Guide entry for this module.

_Domain hint: `Workflow/journey execution orchestration service (Temporal-based)`_

## Responsibility

Bootstraps and exposes the execution service application, wiring together FastAPI routers (context, execute, health, input, journeys, planning, steps, stream) with Temporal SDK clients/workers and the journey store. Manages the lifecycle of the service by initializing shared Temporal clients, starting workers, and coordinating startup/shutdown of workflow and journey storage connections. Serves as the composition root that external hosts invoke to run the execution service.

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
