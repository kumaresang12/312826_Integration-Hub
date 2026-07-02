# Module — `src/execution_service`

_Domain hint: `Workflow/journey execution orchestration via Temporal`_

## Responsibility

Initializes and exposes the execution service as a FastAPI application, managing the lifecycle of Temporal SDK client and worker connections along with journey store services. It aggregates and exposes execution-related API routers (context, execute, health, input, journeys, planning, steps, stream) and provides bootstrap/shutdown hooks for orchestrating workflow execution.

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
| `src/execution_service/__init__.py` | This file serves as the initialization module for the execution_service package. It is currently… | — |
| `src/execution_service/app.py` | Defines the execution service FastAPI application, managing lifecycle (bootstrap and shutdown) of… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
