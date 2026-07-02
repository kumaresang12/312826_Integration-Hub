# Module — `src/execution_service`

_Domain hint: `Workflow/journey execution orchestration service (Temporal-based)`_

## Responsibility

Bootstraps and exposes the execution service application, wiring together FastAPI routers (context, execute, health, input, journeys, planning, steps, stream) with Temporal SDK clients/workers and the journey store. Manages the lifecycle of the service by initializing shared Temporal clients, starting workers, and coordinating startup/shutdown of workflow and journey storage connections. Serves as the composition root that external hosts invoke to run the execution service.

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
| `src/execution_service/__init__.py` | This file serves as the package initializer for the execution_service module. It is currently emp… | — |
| `src/execution_service/app.py` | This file is the main application module for the execution service. It bootstraps the service by… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
