# Module — `src/reinvention_ai_integration_hub/services/temporal_service` (LLD)

The `src/reinvention_ai_integration_hub/services/temporal_service` module acts as the low-level infrastructure primitive for Temporal workflow orchestration within the Integration Hub. Its public surface consists of `TemporalClientWrapper` (which manages connection lifecycle to the Temporal server), plus singleton setters `set_temporal_client` and `set_temporal_worker` that higher-level modules invoke during application bootstrap. Despite exporting a well-defined interface, this module currently has zero fan-in and zero fan-out in the dependency graph—it depends only on third-party `temporalio.client` and collaborates with `services.temporal_planning.worker`, yet no internal modules import it directly. This isolation suggests either that consumption happens through runtime dependency injection or that the wiring to consuming modules has not yet been captured in the static analysis.

The module ships five files including `docker-compose.yml` for PostgreSQL-backed Temporal server deployment and a `README.md` documenting the integration pattern for building service-specific activities and workflows. The absence of internal dependents raises the question of whether `temporal_planning` or other workflow-orchestrating modules are importing from `__init__.py` via a path not yet tracked, or whether this module serves primarily as a deployment harness that external services interact with at runtime. Reviewers should verify that the singleton setters are invoked at the composition root and that downstream modules do consume `TemporalClientWrapper` as intended.

For the full file listing and per-file purpose statements, see the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services/temporal_service`.

_Domain hint: `Workflow orchestration / distributed task execution infrastructure`_

## Responsibility

Provides the foundational Temporal workflow orchestration infrastructure for the Integration Hub, including a `TemporalClientWrapper` that manages connection lifecycle to a Temporal server, singleton setters for the client and worker instances, and containerized deployment configuration (PostgreSQL + Temporal server + Web UI) via docker-compose. It also documents the pattern for building service-specific activities and workflows on top of this base. The module appears isolated in the current dependency graph, suggesting it acts as a low-level infrastructure primitive intended to be consumed by higher-level workflow modules (e.g., `temporal_planning`).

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
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documentation file explaining the Temporal service integration, including server setup, execution… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the package initializer for the temporal_service module, providing singleton… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper class around the Temporal SDK client to manage connections to a Temporal serve… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | This Docker Compose configuration defines the containerized infrastructure for running a Temporal… | `temporal`, `postgresql`, `temporal-ui` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__temporal_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
