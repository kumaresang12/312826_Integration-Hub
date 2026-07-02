# Module — `src/execution_service` (LLD)

The `src/execution_service` module serves as the composition root for the execution service subsystem, bootstrapping a FastAPI application that orchestrates workflow and journey execution atop a Temporal backend. Its public surface—`bootstrap_execution_service`, `shutdown_execution_service`, `get_shared_temporal_sdk_client`, and `get_all_routers`—initializes the shared Temporal SDK client and worker for the execution namespace, manages lifecycle hooks for the journey store, and aggregates eight API routers (context, execute, health, input, journeys, planning, steps, stream) for mounting into a parent app. This module depends on ten internal collaborators within the `execution_service` package but records zero cross-module fan-in and fan-out, indicating it is self-contained in the dependency graph snapshot and does not import from or export to sibling top-level modules.

The module pulls together routers like `execution_service.routers.execute` and `execution_service.routers.journeys`, alongside core infrastructure from `execution_service.core.temporal_client` and `execution_service.core.worker`, yielding a single entry point for execution-related HTTP endpoints. The absence of dependent modules underscores its role as a leaf composition root: no other top-level module imports its symbols, so runtime wiring happens outside the static import graph—likely in a main entry point or service launcher.

For a file-level breakdown of the two files that implement this initialization and aggregation logic, consult the **Codebase Guide** entry for `src/execution_service`.

_Domain hint: `Workflow/journey execution orchestration (Temporal-backed) within an AI integration hub`_

## Responsibility

Bootstraps and exposes the execution service as a FastAPI application module. It initializes the shared Temporal SDK client and worker for the execution namespace, starts up and shuts down the journey store service, and aggregates all execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) for mounting into a parent app. This module is self-contained per the dependency graph (no cross-module fan-in/out recorded), acting as the composition root for the execution service subsystem.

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
| `src/execution_service/__init__.py` | This is an initialization file for the execution_service package. It serves as the package entry… | — |
| `src/execution_service/app.py` | This is the main FastAPI application module for the execution service. It initializes the Tempora… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
