# Module — `src/reinvention_ai_integration_hub/routers`

_Domain hint: `AI/LLM integration hub — HTTP API layer for multi-tenant chat completions, agent registry, and model orchestration`_

## Responsibility

Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub application, exposing endpoints for chat completions (streaming, non-streaming, journey reconnection, cache invalidation), agent lifecycle management (CRUD with tenant-based access), evaluation result retrieval, tenant-scoped model listing, and health/root informational checks. The package aggregates individual router modules and delegates business logic to underlying services, repositories, and auth utilities.

## Public surface

- `chat`
- `health`
- `router`
- `chat_completions`
- `chat_completions_stream`
- `reconnect_journey_stream`
- `invalidate_chat_cache`
- `get_evaluation`
- `list_models`
- `list_agents`
- `get_agent`
- `create_agent`
- `delete_agent`
- `update_agent_status`
- `AgentStatusUpdate`
- `root`
- `health_check`

## Collaborators

- `auth`
- `models.chat_completion`
- `models.agent_registry`
- `models.evaluation`
- `services.journey_builder_service`
- `services.redis_llm_cache_service`
- `services.agent_registry_service`
- `services.manifest_transformer`
- `services.evaluation_service`
- `repositories.tenant_config_repository`
- `utils.validation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This file serves as the routers package initializer for the reinvention_ai_integration_hub applic… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | This file implements a FastAPI router for managing AI agents in the Integration Hub. It provides… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements the chat completions API router for the AI Integration Hub, providing endpoi… | `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, … (+2) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | This file defines the evaluation router for the FastAPI application. It provides HTTP endpoints f… | `router`, `get_evaluation` |
| `src/reinvention_ai_integration_hub/routers/health.py` | Provides health check and root informational endpoints for the API, returning service metadata, s… | `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | This file defines an API router for retrieving available AI models for tenants. It either returns… | `list_models`, `router` |

---

See also: [Modules index](index.md) — every module in this run.
