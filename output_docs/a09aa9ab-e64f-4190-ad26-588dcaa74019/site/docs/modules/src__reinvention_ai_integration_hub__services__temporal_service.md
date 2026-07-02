# Module — `src/reinvention_ai_integration_hub/services/temporal_service`

_Domain hint: `Distributed workflow orchestration infrastructure`_

## Responsibility

Provides the core Temporal workflow infrastructure integration for the Integration Hub, wrapping the Temporal SDK client for connection lifecycle management and acting as a central registry (via singleton setters) for the Temporal client and worker instances used across the application. Includes Docker Compose orchestration for running Temporal server, PostgreSQL persistence, and the Temporal UI, along with environment configuration templates for connection, concurrency, retry, timeout, and HITL settings. This module appears isolated in the current dependency graph, suggesting it is either newly introduced or consumed dynamically at runtime rather than through static imports.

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
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documents the Temporal service architecture, setup instructions, configuration, and patterns for… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the temporal_service package, providing singlet… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper class around the Temporal SDK client that manages connection lifecycle to a Te… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Defines Docker Compose configuration for orchestrating Temporal workflow infrastructure, includin… | `postgresql`, `temporal`, `temporal-ui` |

---

See also: [Modules index](index.md) — every module in this run.
