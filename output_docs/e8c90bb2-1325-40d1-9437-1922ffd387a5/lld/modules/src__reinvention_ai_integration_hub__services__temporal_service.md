# Module — `src/reinvention_ai_integration_hub/services/temporal_service` (LLD)

The `src/reinvention_ai_integration_hub/services/temporal_service` module establishes the foundational workflow orchestration infrastructure by wrapping the Temporal SDK client with connection lifecycle management and global singleton patterns. Its public surface—`TemporalClientWrapper`, `set_temporal_client`, and `set_temporal_worker`—exposes both the connection wrapper and the setter functions intended to share Temporal client and worker instances across the application, signaling a composition root pattern where external callers inject these dependencies at startup. The module depends on `temporalio.client` for SDK primitives and `services.temporal_planning.worker` for workflow-specific task execution, yet the substrate reports zero fan-in and zero fan-out from other application modules, indicating this service layer sits isolated in the dependency graph despite its central orchestration role.

This isolation suggests that higher-level modules have not yet wired their imports through `temporal_service`; the singleton setters imply a manual bootstrap sequence external to the static module graph. The Docker Compose configuration in `docker-compose.yml` and the environment template in `.env.example` confirm that this module also owns deployment configuration for the Temporal Server, PostgreSQL backend, and UI, coupling infrastructure concerns with SDK abstraction. A reader navigating the codebase should treat this module as a standalone service scaffold—intended to be consumed but not yet integrated by dependent workflow modules—and note that its coupling to `services.temporal_planning.worker` creates a direct dependency on workflow-specific logic within what is otherwise a generic client wrapper.

For the complete file listing and per-file responsibilities within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services/temporal_service`.

_Domain hint: `Workflow orchestration infrastructure (Temporal-based durable execution)`_

## Responsibility

Provides the foundational Temporal workflow service infrastructure for the integration hub, wrapping the Temporal SDK client with connection lifecycle management and exposing global singleton setters for sharing the Temporal client and worker across the application. Includes Docker Compose configuration for running Temporal Server, UI, and PostgreSQL backend, along with environment variable templates for configuring connection, task queues, concurrency, retries, and SSE polling. This module appears isolated in the dependency graph, functioning as a standalone service scaffold intended to be consumed by workflow-specific modules (such as `services.temporal_planning.worker` referenced internally).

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
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides an example environment configuration template for the Temporal service, documenting all… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documentation file that describes the Temporal service architecture, provides instructions for se… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the temporal_service package, providing global… | `set_temporal_client`, `set_temporal_worker` |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | This file provides a wrapper class for managing Temporal SDK client connections, handling connect… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Defines Docker Compose configuration for running Temporal workflow infrastructure, including the… | `temporal`, `temporal-ui`, `postgresql` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__temporal_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
