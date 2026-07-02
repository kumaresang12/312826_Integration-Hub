# Module — `src/reinvention_ai_integration_hub/services/temporal_service`

_Domain hint: `Workflow orchestration infrastructure (Temporal-based durable execution)`_

## Responsibility

Provides the foundational Temporal workflow service infrastructure for the integration hub, wrapping the Temporal SDK client with connection lifecycle management and exposing global singleton setters for sharing the Temporal client and worker across the application. Includes Docker Compose configuration for running Temporal Server, UI, and PostgreSQL backend, along with environment variable templates for configuring connection, task queues, concurrency, retries, and SSE polling. This module appears isolated in the dependency graph, functioning as a standalone service scaffold intended to be consumed by workflow-specific modules (such as `services.temporal_planning.worker` referenced internally).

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
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides an example environment configuration template for the Temporal service, documenting all… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documentation file that describes the Temporal service architecture, provides instructions for se… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the temporal_service package, providing global… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | This file provides a wrapper class for managing Temporal SDK client connections, handling connect… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Defines Docker Compose configuration for running Temporal workflow infrastructure, including the… | `temporal`, `temporal-ui`, `postgresql` |

---

See also: [Modules index](index.md) — every module in this run.
