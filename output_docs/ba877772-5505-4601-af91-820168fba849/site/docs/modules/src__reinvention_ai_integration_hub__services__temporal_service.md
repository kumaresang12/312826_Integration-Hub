# Module — `src/reinvention_ai_integration_hub/services/temporal_service`

_Domain hint: `Distributed workflow orchestration infrastructure`_

## Responsibility

Provides shared Temporal workflow infrastructure for the Integration Hub monorepo, wrapping the Temporal SDK client for connection management and exposing singleton accessors for a Temporal client and worker. Includes Docker Compose orchestration for running the Temporal server, UI, and PostgreSQL backend, plus environment configuration templates covering connection settings, task queues, worker concurrency, retries, timeouts, and human-in-the-loop parameters. This module appears isolated in the dependency graph, serving as standalone infrastructure to be consumed by other services requiring durable workflow execution.

## Public surface

- `set_temporal_client`
- `set_temporal_worker`
- `client`
- `worker`
- `TemporalClientWrapper`

## Collaborators

- `temporalio.client`
- `services.temporal_planning.worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides example environment variable configuration template for the Temporal service, defining c… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documents the Temporal Service architecture, setup instructions, configuration, and usage pattern… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the temporal_service package, providing singlet… | `set_temporal_client`, `set_temporal_worker`, `client`, … (+1) |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper around the Temporal SDK client to manage connections to a Temporal server for… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Provides Docker Compose orchestration for Temporal workflow infrastructure, defining services for… | `temporal`, `temporal-ui`, `postgresql` |

---

See also: [Modules index](index.md) — every module in this run.
