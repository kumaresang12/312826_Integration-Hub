# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration platform — orchestration hub for AI model access, agent execution, and chat/evaluation workflows`_

## Responsibility

Top-level package for the AI Integration Hub, exposing a FastAPI application (`app.py`) that wires together middleware (CORS), authentication, static file serving, and routers for chat, evaluation, health, models, and agents. It owns application lifecycle concerns — running Alembic database migrations at startup, bootstrapping the execution service, initializing agent registry and Redis LLM caching, and registering global HTTP and unhandled exception handlers. The graph shows no inbound or outbound module dependencies, indicating this is an isolated top-level entry point that composes lower-level services (execution service, agent registry, Redis cache, tenant database) and router modules into the deployable web service.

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
- `auth`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/__init__.py` | Serves as the package initializer for the reinvention_ai_integration_hub module. This file marks… | — |
| `src/reinvention_ai_integration_hub/app.py` | Main FastAPI application entry point that configures middleware, routers, static file serving, an… | `app`, `startup_event`, `shutdown_event`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
