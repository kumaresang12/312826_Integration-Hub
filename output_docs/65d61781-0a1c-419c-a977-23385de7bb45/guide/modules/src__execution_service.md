# Module — `src/execution_service`

_Domain hint: `Workflow/journey execution orchestration (Temporal-backed) within an AI integration hub`_

## Responsibility

Bootstraps and exposes the execution service as a FastAPI application module. It initializes the shared Temporal SDK client and worker for the execution namespace, starts up and shuts down the journey store service, and aggregates all execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) for mounting into a parent app. This module is self-contained per the dependency graph (no cross-module fan-in/out recorded), acting as the composition root for the execution service subsystem.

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
- `reinvention_ai_integration_hub.repositories.tenant_config_repository`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/__init__.py` | This is an initialization file for the execution_service package. It serves as the package entry… | — |
| `src/execution_service/app.py` | This is the main FastAPI application module for the execution service. It initializes the Tempora… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
