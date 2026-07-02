# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` module serves as the system's sole composition root, assembling a multi-tenant AI orchestration platform into a runnable FastAPI web service. It exports five lifecycle and handler symbols—`app`, `startup_event`, `shutdown_event`, `http_exception_handler`, and `unhandled_exception_handler`—and wires together routers for chat, evaluation, health, models, and agents, while also mounting the nested `execution_service.app` to handle execution requests. During startup it runs Alembic migrations, initializes the execution service client, agent registry, and Redis LLM cache, then configures CORS middleware and static file serving; on shutdown it tears down connections and emits control-plane events via `utils.control_team_event_emitter`.

Despite orchestrating eleven collaborators spanning routers and services, this module reports zero fan-in and zero fan-out, confirming its role as an isolated entry point with no other modules importing from it or layered beneath it. That isolation is intentional for a composition root, but it also means any change to service wiring, middleware configuration, or lifecycle hooks must occur here—there is no delegation to a separate bootstrap layer. The module contains only two files: `__init__.py` and `app.py`, keeping the composition logic compact and centralized.

For the complete file listing and per-file purpose statements inside this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub`.

_Domain hint: `AI/LLM integration platform — a multi-tenant hub orchestrating chat, model evaluation, and agent execution services`_

## Responsibility

Serves as the top-level package for the Reinvention AI Integration Hub, providing the FastAPI application entry point (`app.py`) that wires together the web server: registering routers for chat, evaluation, health, models, and agents; mounting a nested `execution_service.app`; configuring CORS middleware, static files, and exception handlers; and managing startup/shutdown lifecycle including Alembic database migrations and initialization of the execution service client, agent registry, and Redis LLM cache. The module is listed as isolated in the dependency graph, so it acts as the standalone composition root that assembles routers, services, and tenant database configuration into a runnable web service.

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
| `src/reinvention_ai_integration_hub/__init__.py` | Serves as the package initializer for the reinvention_ai_integration_hub module. This file marks… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app`, `startup_event`, `shutdown_event`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
