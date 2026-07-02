# Module — `src/reinvention_ai_integration_hub`

_Domain hint: `AI/LLM integration hub — a multi-tenant service orchestrating chat, model evaluation, and agent execution via FastAPI`_

## Responsibility

This module is the top-level FastAPI application package for the Reinvention AI Integration Hub. Its `app.py` bootstraps the web service by configuring the FastAPI instance, registering routers for chat, evaluation, health, models, and agents, wiring up middleware and global exception handlers, running Alembic database migrations, and managing startup/shutdown lifecycle events that initialize the execution service, agent registry, Redis LLM cache, database connections, and control-team event emitter. The package is currently isolated in the dependency graph, indicating it acts as a standalone service entry point rather than being imported by other modules in the codebase.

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
| `src/reinvention_ai_integration_hub/__init__.py` | This is the main package initialization file for the reinvention_ai_integration_hub module. It se… | — |
| `src/reinvention_ai_integration_hub/app.py` | This file is the main FastAPI application entry point for the Reinvention AI Integration Hub. It… | `app`, `startup_event`, `shutdown_event`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
