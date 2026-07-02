# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration hub — a service aggregating chat, agent, model, and evaluation APIs for an enterprise 'reinvention' platform`_

## Responsibility

Serves as the top-level package for the Reinvention AI Integration Hub, exposing a FastAPI application (`app.py`) that acts as the primary HTTP entry point. It wires together API routers (chat, evaluation, health, models, agents), manages application startup/shutdown lifecycle including database migrations via Alembic, configures CORS and static file serving, and installs custom exception handlers for uniform error reporting. The graph indicates this module is currently isolated (no tracked intra-project fan-in/fan-out), so it appears to be a standalone service boundary that integrates with sibling components (routers, services, execution service, tenant config) via runtime imports rather than tracked package dependencies.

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
| `src/reinvention_ai_integration_hub/__init__.py` | This is an empty package initialization file that marks the reinvention_ai_integration_hub direct… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app`, `startup_event`, `shutdown_event`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
