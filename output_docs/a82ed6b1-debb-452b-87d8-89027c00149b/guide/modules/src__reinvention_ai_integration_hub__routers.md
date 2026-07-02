# Module — `src/reinvention_ai_integration_hub/routers`

_Domain hint: `AI/LLM integration platform — multi-tenant API gateway for chat completions, agent registry, and model orchestration`_

## Responsibility

Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing endpoints for chat completions (standard, streaming, and journey reconnection with Redis-backed semantic caching), agent registry CRUD and status management, model listing (via tenant allowlist or LiteLLM proxy), evaluation result retrieval, and health/service-info checks. Acts as the entry-point web layer that authenticates tenants and delegates to underlying services (agent_registry_service, journey_builder_service, redis_llm_cache_service, evaluation_service, manifest_transformer) and repositories (tenant_config_repository).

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
- `services.agent_registry_service`
- `services.manifest_transformer`
- `services.journey_builder_service`
- `services.redis_llm_cache_service`
- `services.evaluation_service`
- `repositories.tenant_config_repository`
- `models.agent_registry`
- `models.chat_completion`
- `models.evaluation`
- `utils.validation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This file serves as the router module initializer for the reinvention_ai_integration_hub package.… | — |
| `src/reinvention_ai_integration_hub/routers/agents.py` | Provides FastAPI router endpoints for managing AI agents in the registry, including CRUD operatio… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI router endpoints for chat completion functionality with semantic cac… | `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, … (+1) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | Defines FastAPI router for evaluation endpoints, providing REST API access to evaluation results.… | `router` |
| `src/reinvention_ai_integration_hub/routers/health.py` | Provides health check and API information endpoints for the AI Integration Hub service. Exposes r… | `router`, `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | This file implements a FastAPI router endpoint for listing AI models available to tenants. It ret… | `list_models` |

---

See also: [Modules index](index.md) — every module in this run.
