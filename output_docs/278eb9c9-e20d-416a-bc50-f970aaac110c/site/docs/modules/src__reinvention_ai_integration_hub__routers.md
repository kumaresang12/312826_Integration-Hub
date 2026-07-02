# Module — `src/reinvention_ai_integration_hub/routers`

_Domain hint: `AI/LLM integration hub — HTTP API layer for multi-tenant chat completion, agent registry, and model management`_

## Responsibility

Defines the FastAPI HTTP routing layer for the Reinvention AI Integration Hub, exposing endpoints for chat completions (with streaming, semantic caching, and journey reconnection), agent registry CRUD and status management, evaluation result retrieval, tenant-scoped model listing (with LiteLLM proxy fallback), and service health/metadata checks. Each router delegates business logic to the corresponding service or repository layer while enforcing tenant-based authentication.

## Public surface

- `router`
- `chat_completions`
- `chat_completions_stream`
- `reconnect_journey_stream`
- `invalidate_chat_cache`
- `list_agents`
- `get_agent`
- `create_agent`
- `delete_agent`
- `update_agent_status`
- `AgentStatusUpdate`
- `list_models`
- `root`
- `health_check`

## Collaborators

- `auth`
- `services.journey_builder_service`
- `services.redis_llm_cache_service`
- `services.agent_registry_service`
- `services.manifest_transformer`
- `services.evaluation_service`
- `repositories.tenant_config_repository`
- `models.chat_completion`
- `models.agent_registry`
- `models.evaluation`
- `utils.validation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This file serves as the router package initializer for the Reinvention AI Integration Hub. It agg… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | Defines FastAPI router endpoints for managing AI agents in the registry, including CRUD operation… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI router endpoints for chat completion operations, including streaming… | `router`, `chat_completions`, `chat_completions_stream`, … (+2) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | This file defines the FastAPI router for evaluation endpoints. It provides REST API endpoints to… | `router` |
| `src/reinvention_ai_integration_hub/routers/health.py` | Provides health check and API information endpoints for the service. Exposes root endpoint with s… | `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | This file defines API router endpoints for listing AI models available to tenants. It retrieves m… | `list_models`, `router` |

---

See also: [Modules index](index.md) — every module in this run.
