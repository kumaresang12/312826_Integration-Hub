# Module — `src/execution_service` (LLD)

The `src/execution_service` module sits at the composition root for workflow orchestration, exposing four public functions (`get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, `shutdown_execution_service`) that wire together the Temporal SDK client, worker infrastructure, and eight route namespaces. With zero fan-in and zero fan-out at the module boundary, it acts as a pure application entry point—no other module in the codebase depends on it, and it depends on no peer modules, only on its internal router and core subpackages. This isolation is typical for a composition root, concentrating side-effect surfaces (Temporal connections, lifecycle hooks) in a single place while delegating domain logic to `execution_service.routers.*` collaborators.

The two files in this module (`__init__.py`, `app.py`) aggregate routers for context, execute, health, input, journeys, planning, steps, and stream endpoints, then hand them to FastAPI. The bootstrap function initializes `execution_service.core.temporal_client` and `execution_service.core.worker`, ensuring the worker loop is ready before the HTTP server accepts requests; the shutdown counterpart tears down those resources cleanly. Because the module declares no inter-module dependencies, the Temporal SDK and journey store services must be provided by internal packages or injected at runtime.

For the file-level breakdown of `__init__.py` and `app.py`, consult the Codebase Guide entry for `src/execution_service`.

_Domain hint: `Workflow/journey execution orchestration via Temporal`_

## Responsibility

Initializes and exposes the execution service as a FastAPI application, managing the lifecycle of Temporal SDK client and worker connections along with journey store services. It aggregates and exposes execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) and provides bootstrap/shutdown hooks for orchestrating workflow execution.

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
| `src/execution_service/__init__.py` | This file serves as the initialization module for the execution_service package. It is currently… | — |
| `src/execution_service/app.py` | Defines the execution service FastAPI application, managing lifecycle (bootstrap and shutdown) of… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
