# Module — `src/execution_service`

_Domain hint: `Workflow execution orchestration (Temporal-based journey/workflow execution service)`_

## Responsibility

Bootstraps and manages the lifecycle of the execution service, a FastAPI-based microservice that orchestrates workflow execution via Temporal. The `app.py` module initializes the shared Temporal SDK client and workers on the execution namespace, starts the journey store services, aggregates and registers all API routers (context, execute, health, input, journeys, planning, steps, stream), and handles graceful startup and shutdown. This module operates as a self-contained service entry point with no cross-module graph dependencies reported.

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
| `src/execution_service/__init__.py` | This is an empty initialization file for the execution_service package. It serves to mark the dir… | — |
| `src/execution_service/app.py` | Entry point and bootstrap module for the execution service. Initializes Temporal client and worke… | `get_shared_temporal_sdk_client`, `get_all_routers`, `bootstrap_execution_service`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
