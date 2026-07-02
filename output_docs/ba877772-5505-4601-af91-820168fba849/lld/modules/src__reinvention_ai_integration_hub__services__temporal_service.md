# Module — `src/reinvention_ai_integration_hub/services/temporal_service` (LLD)

The `src/reinvention_ai_integration_hub/services/temporal_service` module wraps the Temporal SDK to provide shared workflow orchestration infrastructure across the Integration Hub monorepo. It exposes five public symbols—`set_temporal_client`, `set_temporal_worker`, `client`, `worker`, and `TemporalClientWrapper`—that serve as singleton accessors and setters for connection management, allowing downstream consumers to execute durable workflows without managing Temporal connection state themselves. The module ships with Docker Compose orchestration for the Temporal server, UI, and PostgreSQL backend, plus environment templates that configure task queues, worker concurrency, retries, timeouts, and human-in-the-loop parameters.

Fan-in and fan-out are both zero, signaling that no other modules in this codebase currently depend on `temporal_service` and it depends on no peer modules—only external collaborators `temporalio.client` and `services.temporal_planning.worker`. This isolation suggests the module was built as standalone infrastructure, likely intended for future consumption by services requiring workflow durability, or already consumed through dynamic imports not captured in the static dependency graph. The coupling to `services.temporal_planning.worker` implies an existing workflow definition lives outside this module, waiting to be registered with the worker singleton.

For the five files inside this module—including `client.py`, `__init__.py`, `.env.example`, `README.md`, and `docker-compose.yml`—see the Codebase Guide entry for `src/reinvention_ai_integration_hub/services/temporal_service`.

_Domain hint: `Distributed workflow orchestration infrastructure`_

## Responsibility

Provides shared Temporal workflow infrastructure for the Integration Hub monorepo, wrapping the Temporal SDK client for connection management and exposing singleton accessors for a Temporal client and worker. Includes Docker Compose orchestration for running the Temporal server, UI, and PostgreSQL backend, plus environment configuration templates covering connection settings, task queues, worker concurrency, retries, timeouts, and human-in-the-loop parameters. This module appears isolated in the dependency graph, serving as standalone infrastructure to be consumed by other services requiring durable workflow execution.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 5 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `set_temporal_client`
- `set_temporal_worker`
- `client`
- `worker`
- `TemporalClientWrapper`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/temporal_service/.env.example` | Provides example environment variable configuration template for the Temporal service, defining c… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/README.md` | Documents the Temporal Service architecture, setup instructions, configuration, and usage pattern… | — |
| `src/reinvention_ai_integration_hub/services/temporal_service/__init__.py` | This file serves as the initialization module for the temporal_service package, providing singlet… | `set_temporal_client`, `set_temporal_worker`, `client`, … (+1) |
| `src/reinvention_ai_integration_hub/services/temporal_service/client.py` | Provides a wrapper around the Temporal SDK client to manage connections to a Temporal server for… | `TemporalClientWrapper` |
| `src/reinvention_ai_integration_hub/services/temporal_service/docker-compose.yml` | Provides Docker Compose orchestration for Temporal workflow infrastructure, defining services for… | `temporal`, `temporal-ui`, `postgresql` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__temporal_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
