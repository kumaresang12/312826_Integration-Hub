# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` module serves as the composition root for a multi-tenant AI service, exposing a FastAPI application that orchestrates chat, model evaluation, and agent execution. With a fan-in of zero and no dependent modules, it sits at the top of the call graph; no other package imports it, confirming its role as the service entry point. The public surface exports `app`, three lifecycle hooks (`startup_event`, `shutdown_event`), and two exception handlers, all residing in the two-file package that wires together eleven collaborators spanning routers (`routers.chat`, `routers.evaluation`, `routers.health`, `routers.models`, `routers.agents`), services (`services.execution_service_client`, `services.agent_registry_service`, `services.redis_llm_cache_service`), and infrastructure (`execution_service.app`, `tenantconfig.database`).

The module's `app.py` performs classic bootstrapping: registering router blueprints, applying middleware, running Alembic migrations, and attaching global exception handlers. Startup and shutdown events centralize side-effect initialization—database connections, Redis cache, agent registry, execution service client, and control-team event emitter—creating a single point of control for service lifecycle. Because this module has zero fan-out (no other modules depend on it) and coordinates so many collaborators, any architectural change to routing or middleware flows through here, making it a natural chokepoint for observability and cross-cutting concerns.

For the full file listing and line-level details, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub`, which enumerates `__init__.py` and `app.py` alongside their exported symbols and internal structure.

_Domain hint: `AI/LLM integration hub — a multi-tenant service orchestrating chat, model evaluation, and agent execution via FastAPI`_

## Responsibility

This module is the top-level FastAPI application package for the Reinvention AI Integration Hub. Its `app.py` bootstraps the web service by configuring the FastAPI instance, registering routers for chat, evaluation, health, models, and agents, wiring up middleware and global exception handlers, running Alembic database migrations, and managing startup/shutdown lifecycle events that initialize the execution service, agent registry, Redis LLM cache, database connections, and control-team event emitter. The package is currently isolated in the dependency graph, indicating it acts as a standalone service entry point rather than being imported by other modules in the codebase.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 5 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `startup_event`
- `shutdown_event`
- `http_exception_handler`
- `unhandled_exception_handler`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | This is the main package initialization file for the reinvention_ai_integration_hub module. It se… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app`, `startup_event`, `shutdown_event`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
