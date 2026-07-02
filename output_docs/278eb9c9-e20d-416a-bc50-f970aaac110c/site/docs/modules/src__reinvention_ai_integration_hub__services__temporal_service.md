# Module — `src/reinvention_ai_integration_hub/services/temporal_service`

_Domain hint: `Workflow orchestration infrastructure (Temporal integration)`_

## Responsibility

Provides infrastructure and configuration for integrating Temporal workflow orchestration into the Integration Hub. This module wraps the Temporal SDK client (`TemporalClientWrapper`) for managing connections to a Temporal server, exposes global setters (`set_temporal_client`, `set_temporal_worker`) for singleton access to the client and worker throughout the application, and supplies deployment scaffolding via a `docker-compose.yml` (Temporal server, PostgreSQL backend, web UI) and a `.env.example` template. It is an isolated service module intended to be consumed by workflow-hosting modules that need a configured Temporal client/worker.

## Public surface

- `set_temporal_client`
- `set_temporal_worker`
- `TemporalClientWrapper`

## Collaborators

- `temporalio.client`
- `services.temporal_planning.worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides an example environment configuration file that documents all required and optional envir… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | This README file documents the Temporal service architecture, setup instructions, and integration… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the Temporal service, providing global access p… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper class for managing Temporal SDK client connections, including connecting to an… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Defines a Docker Compose configuration for running Temporal workflow infrastructure, including a… | `temporal`, `temporal-postgresql`, `temporal-ui`, … (+1) |

---

See also: [Modules index](index.md) — every module in this run.
