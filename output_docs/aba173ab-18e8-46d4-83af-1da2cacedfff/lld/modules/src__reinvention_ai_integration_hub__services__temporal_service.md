# Module — `src/reinvention_ai_integration_hub/services/temporal_service` (LLD)

The `src/reinvention_ai_integration_hub/services/temporal_service` module serves as the foundational workflow orchestration layer, packaging both local Docker Compose infrastructure (PostgreSQL, Temporal server, Web UI) and runtime SDK abstractions. Its public surface exports `TemporalClientWrapper` for managing SDK connection lifecycle, `PlanningTemporalWorker` for polling the planning task queue, and two singleton accessors (`set_temporal_client`, `set_temporal_worker`) intended to register global instances during application bootstrap. Despite this composition-root‑like design, the module shows zero fan‑in—no analyzed modules import from it—suggesting either workflow consumers live outside the analyzed subset or the integration points are dynamically wired at runtime rather than through explicit Python imports.

The module's collaborators are minimal: it depends on `temporalio.client` (the official SDK) and on `services.temporal_planning.worker`, which likely defines activity or workflow implementations registered by `PlanningTemporalWorker`. The `.env.example` file documents connection strings, task‑queue names, concurrency settings, and human‑in‑the‑loop (HITL) configuration, indicating that operational parameters are externalized and that the service is intended to coordinate long-running, multi‑step processes with optional manual gates. The absence of dependent modules means reviewers cannot trace call sites directly; understanding how client and worker singletons are consumed will require examining the application entry point or a separate initialization harness outside this tree.

For file‑level details—including the `__init__.py` singleton registry, `client.py` wrapper class, `docker-compose.yml` stack definition, and configuration templates—refer to the **Codebase Guide** entry for this module.

_Domain hint: `Workflow orchestration / Temporal infrastructure`_

## Responsibility

Provides shared Temporal workflow infrastructure for the application, including a Docker Compose stack (PostgreSQL, Temporal server, Web UI) for running Temporal locally, a base `TemporalClientWrapper` that manages SDK connection lifecycle, and singleton accessors (`set_temporal_client`, `set_temporal_worker`) that register global instances of the client and a `PlanningTemporalWorker` for use across services. Also supplies `.env.example` documenting connection settings, task queues, concurrency, retries, timeouts, and HITL configuration. Currently isolated in the dependency graph — no other modules import from it in the analyzed graph, though it is designed as foundational infrastructure to be consumed by workflow/activity implementations elsewhere.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 4 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TemporalClientWrapper`
- `PlanningTemporalWorker`
- `set_temporal_client`
- `set_temporal_worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides example environment variable configuration template for the Temporal service. Defines co… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | This file documents the Temporal service infrastructure for the monorepo, explaining server setup… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the entry point for the temporal_service module, providing singleton accessor… | `set_temporal_client`, `set_temporal_worker`, `TemporalClientWrapper`, … (+1) |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | This file provides a wrapper class for the Temporal SDK client that manages connections to a Temp… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | This file defines the Docker Compose orchestration for Temporal workflow infrastructure, configur… | `temporal`, `temporal-postgresql`, `temporal-web` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__temporal_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
