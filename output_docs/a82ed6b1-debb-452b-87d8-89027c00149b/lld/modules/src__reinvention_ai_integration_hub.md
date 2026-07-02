# Module — `src/reinvention_ai_integration_hub` (LLD)

The `src/reinvention_ai_integration_hub` directory acts as the composition root for the entire AI integration platform, exposing a single FastAPI `app` instance that orchestrates routers, services, and middleware. With fan-in of zero and fan-out of zero at the module level, this package sits outside the inter-module dependency graph—its internal logic directly imports collaborators like `routers.chat`, `routers.evaluation`, `routers.models`, `routers.agents`, `execution_service.app`, `services.execution_service_client`, `services.agent_registry_service`, and `services.redis_llm_cache_service` to mount routes, initialize caching, and configure multi-tenant database migrations via Alembic. The composition happens in `app.py`, which also installs CORS middleware and global exception handlers, making this the single entry point for HTTP traffic into the integration hub.

Because this module depends on eleven collaborators but no other module depends on it, changes here ripple outward to router and service interfaces but remain isolated from the rest of the codebase. The two-file structure (`__init__.py` and `app.py`) keeps startup orchestration explicit: `app.py` performs the wiring, while `__init__.py` re-exports the configured app for deployment tooling. The lack of fan-in confirms that no downstream module imports from this package—typical for a top-level application entry point—so refactoring router mount order or service initialization sequence stays local.

For a file-level breakdown of `__init__.py` and `app.py`, see the Codebase Guide entry for this module.

_Domain hint: `AI/LLM integration and orchestration platform (multi-tenant AI service hub)`_

## Responsibility

Serves as the top-level package and FastAPI application entry point for the Reinvention AI Integration Hub. It bootstraps the web server (`app.py`), configures CORS middleware, mounts routers for chat, evaluation, health, models, and agents, runs Alembic database migrations at startup, initializes downstream services (execution service, agent registry, Redis LLM cache), and installs global exception handlers. This module is the composition root that wires routers, services, and tenant database configuration together for the integration hub.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 1 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | This is the main package initializer for the reinvention_ai_integration_hub module. It serves as… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
