# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration and orchestration hub (multi-tenant AI service gateway)`_

## Responsibility

Serves as the top-level package for the AI Integration Hub, providing a FastAPI application (`app.py`) that acts as the main web server entry point. It configures HTTP routes for chat, evaluation, health checks, models, and agents; wires up middleware, exception handlers, and application lifecycle hooks (startup/shutdown); runs Alembic database migrations; and initializes supporting services such as the execution service client, agent registry, Redis LLM cache, tenant database, and control team event emitter. The package is currently isolated in the dependency graph, indicating it is a standalone service.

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
- `tenantconfig.database`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | This is the package initialization file for reinvention_ai_integration_hub. It serves as the entr… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point that sets up the web server, configures rou… | `app`, `startup_event`, `shutdown_event`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
