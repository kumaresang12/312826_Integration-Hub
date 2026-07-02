# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration platform — a multi-tenant hub orchestrating chat, model evaluation, and agent execution services`_

## Responsibility

Serves as the top-level package for the Reinvention AI Integration Hub, providing the FastAPI application entry point (`app.py`) that wires together the web server: registering routers for chat, evaluation, health, models, and agents; mounting a nested `execution_service.app`; configuring CORS middleware, static files, and exception handlers; and managing startup/shutdown lifecycle including Alembic database migrations and initialization of the execution service client, agent registry, and Redis LLM cache. The module is listed as isolated in the dependency graph, so it acts as the standalone composition root that assembles routers, services, and tenant database configuration into a runnable web service.

## Public surface

- `app`
- `startup_event`
- `shutdown_event`
- `http_exception_handler`
- `unhandled_exception_handler`

## Collaborators

- `routers.chat`
- `routers.evaluation`
- `routers.health`
- `routers.models`
- `routers.agents`
- `execution_service.app`
- `services.execution_service_client`
- `services.agent_registry_service`
- `services.redis_llm_cache_service`
- `utils.control_team_event_emitter`
- `tenantconfig.database`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | Serves as the package initializer for the reinvention_ai_integration_hub module. This file marks… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app`, `startup_event`, `shutdown_event`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
