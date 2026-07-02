# Module — `src/reinvention_ai_integration_hub/services/temporal_service`

_Domain hint: `Workflow orchestration / distributed task execution infrastructure`_

## Responsibility

Provides the foundational Temporal workflow orchestration infrastructure for the Integration Hub, including a `TemporalClientWrapper` that manages connection lifecycle to a Temporal server, singleton setters for the client and worker instances, and containerized deployment configuration (PostgreSQL + Temporal server + Web UI) via docker-compose. It also documents the pattern for building service-specific activities and workflows on top of this base. The module appears isolated in the current dependency graph, suggesting it acts as a low-level infrastructure primitive intended to be consumed by higher-level workflow modules (e.g., `temporal_planning`).

## Public surface

- `TemporalClientWrapper`
- `set_temporal_client`
- `set_temporal_worker`

## Collaborators

- `temporalio.client`
- `services.temporal_planning.worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides example environment variable configuration template for the Temporal service, documentin… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documentation file explaining the Temporal service integration, including server setup, execution… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the package initializer for the temporal_service module, providing singleton… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper class around the Temporal SDK client to manage connections to a Temporal serve… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | This Docker Compose configuration defines the containerized infrastructure for running a Temporal… | `temporal`, `postgresql`, `temporal-ui` |

---

See also: [Modules index](index.md) — every module in this run.
