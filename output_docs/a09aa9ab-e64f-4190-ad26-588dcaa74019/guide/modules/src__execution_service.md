# Module — `src/execution_service`

_Domain hint: `Workflow/journey execution orchestration service (Temporal-based)`_

## Responsibility

Bootstraps and exposes the execution service as a FastAPI application. Initializes the shared Temporal SDK client and worker, wires up the journey store service, and aggregates all API routers (health, journeys, steps, execute, stream, input, planning, context) that expose the service's HTTP surface. Provides lifecycle hooks for startup and shutdown of the execution service infrastructure. This module is currently isolated in the dependency graph, indicating it functions as a standalone service entry point.

## Public surface

- `get_shared_temporal_sdk_client`
- `get_all_routers`
- `bootstrap_execution_service`
- `shutdown_execution_service`

## Collaborators

- `execution_service.routers.context`
- `execution_service.routers.execute`
- `execution_service.routers.health`
- `execution_service.routers.input`
- `execution_service.routers.journeys`
- `execution_service.routers.planning`
- `execution_service.routers.steps`
- `execution_service.routers.stream`
- `execution_service.core.temporal_client`
- `execution_service.core.worker`
- `execution_service.services.journey_store`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/__init__.py` | This is the execution service package initialization file. It serves as the entry point for the e… | — |
| `src/execution_service/app.py` | This file is the main application entry point for the execution service. It bootstraps the FastAP… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
