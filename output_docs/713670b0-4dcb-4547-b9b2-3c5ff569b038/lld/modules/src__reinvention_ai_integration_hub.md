# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` module functions as the composition root for a multi-tenant AI orchestration platform, exposing three lifecycle hooks—`app`, `startup_event`, and `shutdown_event`—that wire together five HTTP routers (`routers.chat`, `routers.evaluation`, `routers.health`, `routers.models`, `routers.agents`) and four backing services (`services.execution_service_client`, `services.agent_registry_service`, `services.redis_llm_cache_service`, `tenantconfig.database`). The package `__init__.py` is empty; `app.py` carries the entire assembly burden, constructing the FastAPI instance and coordinating startup dependencies like database migrations and cache warm-up. With zero fan-in and zero fan-out at the module level, this directory sits alone as the application entry point—no other modules import from it, and it imports from none, relying instead on eleven internal collaborators that live elsewhere in the tree.

The public surface is deliberately minimal: `app` exposes the FastAPI instance for ASGI servers, while `startup_event` and `shutdown_event` provide explicit lifecycle hooks that external deployment tooling can invoke. This design keeps the composition logic centralized but introduces coupling risk—if `app.py` grows to orchestrate additional services (execution, registry, cache) without factoring out assembly concerns, the file will become a maintenance chokepoint. The absence of any dependent modules confirms that nothing else in the codebase re-uses this wiring; the hub exists to be run, not imported.

For the file-level breakdown of `__init__.py` and `app.py`, including migration scripts and service initialization order, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub`.

_Domain hint: `AI/LLM integration and orchestration platform (multi-tenant AI service hub)`_

## Responsibility

Serves as the top-level FastAPI application package for the AI Integration Hub, wiring together HTTP routers (chat, evaluation, health, models, agents), backing services (execution service, agent registry, Redis LLM cache), tenant database configuration and Alembic migrations, and orchestrating startup/shutdown lifecycle events for the web server. The package initializer is currently empty; `app.py` is the actual composition root.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `startup_event`
- `shutdown_event`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | This is the main package initializer for reinvention_ai_integration_hub. It currently serves as a… | — |
| `src/reinvention_ai_integration_hub/app.py` | Main FastAPI application entry point that configures the web server, registers API routers, sets… | `app`, `startup_event`, `shutdown_event` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
