# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` module serves as the composition root for a multi-tenant AI service gateway, exposing a FastAPI application that orchestrates HTTP routes for chat, evaluation, health checks, models, and agents. Its public surface—`app`, `startup_event`, `shutdown_event`, and two exception handlers—is minimal by design, reflecting its role as a top-level entry point rather than a library. The module initializes eleven internal collaborators during application startup, including `services.execution_service_client`, `services.agent_registry_service`, `services.redis_llm_cache_service`, and `tenantconfig.database`, then wires them into routers (`routers.chat`, `routers.evaluation`, `routers.models`, `routers.agents`) before running Alembic migrations and emitting control team events.

Zero fan-in and zero fan-out in the dependency graph confirm this module's isolation: no other package imports from it, and it depends on no sibling modules—only internal routers and services. This arrangement is typical for a service boundary, where the composition root stands alone and downstream components remain internal. However, the lack of external dependents also means any behavioral contract expressed by `app` or the lifecycle hooks must be validated through integration tests rather than static import analysis.

For a complete file listing and purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub`, which enumerates `__init__.py` and `app.py` along with their initialization and middleware setup logic.

_Domain hint: `AI/LLM integration and orchestration hub (multi-tenant AI service gateway)`_

## Responsibility

Serves as the top-level package for the AI Integration Hub, providing a FastAPI application (`app.py`) that acts as the main web server entry point. It configures HTTP routes for chat, evaluation, health checks, models, and agents; wires up middleware, exception handlers, and application lifecycle hooks (startup/shutdown); runs Alembic database migrations; and initializes supporting services such as the execution service client, agent registry, Redis LLM cache, tenant database, and control team event emitter. The package is currently isolated in the dependency graph, indicating it is a standalone service.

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
| `src/reinvention_ai_integration_hub/__init__.py` | This is the package initialization file for reinvention_ai_integration_hub. It serves as the entr… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point that sets up the web server, configures rou… | `app`, `startup_event`, `shutdown_event`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
