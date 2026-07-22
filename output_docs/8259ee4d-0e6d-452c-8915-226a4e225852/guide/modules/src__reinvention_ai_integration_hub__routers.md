# Module — `src/reinvention_ai_integration_hub/routers`

_Domain hint: `AI/LLM integration hub — HTTP API layer for multi-tenant chat completions, agent management, and model orchestration`_

## Responsibility

Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub service, exposing endpoints for chat completions (streaming, non-streaming, journey reconnection, and cache invalidation), agent registry CRUD operations, evaluation result retrieval, tenant-scoped model listing, and health/root service metadata. Acts as the entry-point boundary that wires incoming HTTP requests to underlying services (journey builder, agent registry, evaluation, semantic cache) with tenant-based authentication via `auth` dependencies.

## Public surface

- `chat`
- `health`
- `chat_completions`
- `chat_completions_stream`
- `reconnect_journey_stream`
- `invalidate_chat_cache`
- `get_agent`
- `list_agents`
- `create_agent`
- `delete_agent`
- `update_agent_status`
- `AgentStatusUpdate`
- `get_evaluation`
- `list_models`
- `router`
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
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This is the routers package initializer for the reinvention_ai_integration_hub application. It ag… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | This file implements the FastAPI router for agent management endpoints, providing CRUD operations… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI router endpoints for chat completion operations with semantic cachin… | `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, … (+1) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | Provides FastAPI routing endpoints for evaluation operations, specifically retrieving evaluation… | `get_evaluation` |
| `src/reinvention_ai_integration_hub/routers/health.py` | This file defines health check and root API endpoints for the reinvention AI integration hub serv… | `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | This router file provides an API endpoint for listing AI models available to a tenant. It retriev… | `list_models`, `router` |

---

See also: [Modules index](index.md) — every module in this run.
