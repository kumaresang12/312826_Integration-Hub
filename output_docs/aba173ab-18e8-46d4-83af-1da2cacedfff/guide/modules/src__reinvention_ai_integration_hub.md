# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration and orchestration platform (multi-tenant AI service hub)`_

## Responsibility

Serves as the top-level package and FastAPI application entry point for the Reinvention AI Integration Hub. It bootstraps the web server (`app.py`), configures CORS middleware, mounts routers for chat, evaluation, health, models, and agents, runs Alembic database migrations at startup, initializes downstream services (execution service, agent registry, Redis LLM cache), and installs global exception handlers. This module is the composition root that wires routers, services, and tenant database configuration together for the integration hub.

## Public surface

- `app`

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
| `src/reinvention_ai_integration_hub/__init__.py` | This is the main package initializer for the reinvention_ai_integration_hub module. It serves as… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app` |

---

See also: [Modules index](index.md) — every module in this run.
