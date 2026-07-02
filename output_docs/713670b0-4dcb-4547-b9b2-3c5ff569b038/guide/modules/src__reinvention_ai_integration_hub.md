# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration and orchestration platform (multi-tenant AI service hub)`_

## Responsibility

Serves as the top-level FastAPI application package for the AI Integration Hub, wiring together HTTP routers (chat, evaluation, health, models, agents), backing services (execution service, agent registry, Redis LLM cache), tenant database configuration and Alembic migrations, and orchestrating startup/shutdown lifecycle events for the web server. The package initializer is currently empty; `app.py` is the actual composition root.

## Public surface

- `app`
- `startup_event`
- `shutdown_event`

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
| `src/reinvention_ai_integration_hub/__init__.py` | This is the main package initializer for reinvention_ai_integration_hub. It currently serves as a… | — |
| `src/reinvention_ai_integration_hub/app.py` | Main FastAPI application entry point that configures the web server, registers API routers, sets… | `app`, `startup_event`, `shutdown_event` |

---

See also: [Modules index](index.md) — every module in this run.
