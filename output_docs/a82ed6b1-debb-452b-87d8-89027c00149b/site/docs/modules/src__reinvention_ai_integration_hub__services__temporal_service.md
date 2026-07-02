# Module — `src/reinvention_ai_integration_hub/services/temporal_service`

_Domain hint: `Workflow orchestration / Temporal infrastructure`_

## Responsibility

Provides shared Temporal workflow infrastructure for the application, including a Docker Compose stack (PostgreSQL, Temporal server, Web UI) for running Temporal locally, a base `TemporalClientWrapper` that manages SDK connection lifecycle, and singleton accessors (`set_temporal_client`, `set_temporal_worker`) that register global instances of the client and a `PlanningTemporalWorker` for use across services. Also supplies `.env.example` documenting connection settings, task queues, concurrency, retries, timeouts, and HITL configuration. Currently isolated in the dependency graph — no other modules import from it in the analyzed graph, though it is designed as foundational infrastructure to be consumed by workflow/activity implementations elsewhere.

## Public surface

- `TemporalClientWrapper`
- `PlanningTemporalWorker`
- `set_temporal_client`
- `set_temporal_worker`

## Collaborators

- `temporalio.client`
- `services.temporal_planning.worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides example environment variable configuration template for the Temporal service. Defines co… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | This file documents the Temporal service infrastructure for the monorepo, explaining server setup… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the entry point for the temporal_service module, providing singleton accessor… | `set_temporal_client`, `set_temporal_worker`, `TemporalClientWrapper`, … (+1) |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | This file provides a wrapper class for the Temporal SDK client that manages connections to a Temp… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | This file defines the Docker Compose orchestration for Temporal workflow infrastructure, configur… | `temporal`, `temporal-postgresql`, `temporal-web` |

---

See also: [Modules index](index.md) — every module in this run.
