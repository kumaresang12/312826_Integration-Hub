# Module — `src/reinvention_ai_integration_hub/services/temporal_service` (LLD)

The `src/reinvention_ai_integration_hub/services/temporal_service` module wraps the Temporal SDK client to manage connection lifecycle for distributed workflow orchestration, exposing three public symbols: `TemporalClientWrapper`, `set_temporal_client`, and `set_temporal_worker`. These singleton setters suggest a service locator pattern, allowing the application to register client and worker instances at runtime rather than through constructor injection. The module depends on `temporalio.client` for SDK primitives and `services.temporal_planning.worker` for worker registration, yet shows zero fan-in and zero fan-out in the static dependency graph—indicating that its consumers likely resolve it dynamically or through framework hooks rather than explicit imports.

This isolation carries implications for navigability: engineers tracing a workflow execution path won't find static call chains leading here, requiring them to search for `set_temporal_client` invocations or inspect runtime binding logic. The module ships with Docker Compose orchestration (`docker-compose.yml`) for Temporal server, PostgreSQL, and the web UI, positioning it as the infrastructure composition root for workflow execution. The five files include environment templates (`.env.example`) and a README documenting setup patterns, suggesting this module is intended as a self-contained deployment unit.

For the complete file manifest and per-file purpose summaries, see the Codebase Guide entry for this module.

_Domain hint: `Distributed workflow orchestration infrastructure`_

## Responsibility

Provides the core Temporal workflow infrastructure integration for the Integration Hub, wrapping the Temporal SDK client for connection lifecycle management and acting as a central registry (via singleton setters) for the Temporal client and worker instances used across the application. Includes Docker Compose orchestration for running Temporal server, PostgreSQL persistence, and the Temporal UI, along with environment configuration templates for connection, concurrency, retry, timeout, and HITL settings. This module appears isolated in the current dependency graph, suggesting it is either newly introduced or consumed dynamically at runtime rather than through static imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `TemporalClientWrapper`
- `set_temporal_client`
- `set_temporal_worker`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides example environment variable configuration template for the Temporal service, documentin… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documents the Temporal service architecture, setup instructions, configuration, and patterns for… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the temporal_service package, providing singlet… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper class around the Temporal SDK client that manages connection lifecycle to a Te… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Defines Docker Compose configuration for orchestrating Temporal workflow infrastructure, includin… | `postgresql`, `temporal`, `temporal-ui` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__temporal_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
