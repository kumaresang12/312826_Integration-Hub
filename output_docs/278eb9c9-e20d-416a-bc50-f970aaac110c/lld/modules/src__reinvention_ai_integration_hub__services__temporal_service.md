# Module — `src/reinvention_ai_integration_hub/services/temporal_service` (LLD)

The `src/reinvention_ai_integration_hub/services/temporal_service` module serves as the composition root for Temporal workflow orchestration infrastructure, wrapping the `temporalio.client` SDK and establishing singleton access patterns for client and worker instances across the Integration Hub. It exports a minimal public surface—`TemporalClientWrapper`, `set_temporal_client`, and `set_temporal_worker`—that higher-level workflow-hosting modules consume to obtain configured connections without managing SDK initialization themselves. This design isolates Temporal-specific concerns (connection pooling, namespace configuration, server discovery) from business workflows, though it introduces global state that can complicate testing if not carefully mocked.

With zero fan-in and zero fan-out at the module level, `temporal_service` stands as a leaf in the module dependency graph, yet its collaborators reveal runtime coupling: it directly imports `temporalio.client` for SDK functionality and `services.temporal_planning.worker` to register workflow and activity implementations. The singleton setters exported by `__init__.py` imply that client and worker instances are mutually exclusive singletons, a constraint that callers must respect to avoid undefined behaviour during concurrent initialization. The module also ships deployment scaffolding—`docker-compose.yml` provisions a Temporal server, PostgreSQL backend, and web UI, while `.env.example` documents required environment variables—ensuring that downstream teams can spin up local orchestration infrastructure without reverse-engineering connection strings.

For the complete file inventory and per-file purpose descriptions, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services/temporal_service`, which enumerates all five assets including the wrapper implementation in `client.py` and the initialization logic in `__init__.py`.

_Domain hint: `Workflow orchestration infrastructure (Temporal integration)`_

## Responsibility

Provides infrastructure and configuration for integrating Temporal workflow orchestration into the Integration Hub. This module wraps the Temporal SDK client (`TemporalClientWrapper`) for managing connections to a Temporal server, exposes global setters (`set_temporal_client`, `set_temporal_worker`) for singleton access to the client and worker throughout the application, and supplies deployment scaffolding via a `docker-compose.yml` (Temporal server, PostgreSQL backend, web UI) and a `.env.example` template. It is an isolated service module intended to be consumed by workflow-hosting modules that need a configured Temporal client/worker.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 3 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `set_temporal_client`
- `set_temporal_worker`
- `TemporalClientWrapper`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides an example environment configuration file that documents all required and optional envir… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | This README file documents the Temporal service architecture, setup instructions, and integration… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the Temporal service, providing global access p… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper class for managing Temporal SDK client connections, including connecting to an… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Defines a Docker Compose configuration for running Temporal workflow infrastructure, including a… | `temporal`, `temporal-postgresql`, `temporal-ui`, … (+1) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__temporal_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
