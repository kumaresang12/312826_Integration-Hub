# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` module serves as the composition root for the AI Integration Hub web service, assembling routers (`routers.chat`, `routers.evaluation`, `routers.health`, `routers.models`, `routers.agents`) and infrastructure collaborators (`services.execution_service_client`, `services.agent_registry_service`, `services.redis_llm_cache_service`, `tenantconfig.database`) into a single FastAPI application. Its public surface exports the `app` instance alongside lifecycle hooks (`startup_event`, `shutdown_event`) and exception handlers (`http_exception_handler`, `unhandled_exception_handler`), making it the sole entry point for HTTP traffic and application initialization. With zero fan-in and fan-out at the module level, this package sits atop the dependency graph, pulling together concerns that span authentication, CORS middleware, static file serving, Alembic migrations, and execution service bootstrapping without exposing its internals to peer modules.

The two files inside wire the application and re-export its symbols: `app.py` instantiates the FastAPI object, mounts routers, registers middleware, and attaches the lifecycle event handlers that run database migrations and initialize caching at startup. Because this module depends on ten distinct collaborators but no other *module* depends on it, refactoring its composition logic will not ripple outward, though coupling to the router and service APIs means changes in those layers may require updates here. The absence of degraded files and the narrow public surface keep the entry point maintainable, though the flat collaborator fan-out of twelve imports signals that this is where cross-cutting concerns converge.

For the complete file listing and per-file purpose statements, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub`.

_Domain hint: `AI/LLM integration platform — orchestration hub for AI model access, agent execution, and chat/evaluation workflows`_

## Responsibility

Top-level package for the AI Integration Hub, exposing a FastAPI application (`app.py`) that wires together middleware (CORS), authentication, static file serving, and routers for chat, evaluation, health, models, and agents. It owns application lifecycle concerns — running Alembic database migrations at startup, bootstrapping the execution service, initializing agent registry and Redis LLM caching, and registering global HTTP and unhandled exception handlers. The graph shows no inbound or outbound module dependencies, indicating this is an isolated top-level entry point that composes lower-level services (execution service, agent registry, Redis cache, tenant database) and router modules into the deployable web service.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 5 symbol(s) |
| Collaborators | 12 |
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
| `src/reinvention_ai_integration_hub/app.py` | Main FastAPI application entry point that configures middleware, routers, static file serving, an… | `app`, `startup_event`, `shutdown_event`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
