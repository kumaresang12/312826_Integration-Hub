# Module — `src/execution_service`

_Domain hint: `Workflow/journey execution orchestration (Temporal-backed execution service)`_

## Responsibility

Bootstraps and exposes the execution service as a runnable application module. It initializes the Temporal SDK client and worker, wires the journey store, aggregates all FastAPI routers (context, execute, health, input, journeys, planning, steps, stream), and manages the service's startup/shutdown lifecycle. Acts as the composition root that ties together core Temporal infrastructure, service-layer stores, and HTTP routing for downstream consumers to mount.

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
