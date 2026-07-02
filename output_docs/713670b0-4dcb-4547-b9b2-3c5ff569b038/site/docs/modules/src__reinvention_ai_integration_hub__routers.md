# Module — `src/reinvention_ai_integration_hub/routers`

_Domain hint: `AI/LLM integration platform API layer (multi-tenant chat, agent registry, and model orchestration)`_

## Responsibility

This module defines the FastAPI routing layer for the reinvention AI integration hub, exposing HTTP endpoints for the application's core capabilities. It aggregates routers for chat completions (with Redis semantic caching and streaming support), agent registry CRUD operations, evaluation result retrieval, model listing (with tenant allowlist and LiteLLM proxy fallback), and service health/metadata checks. Handlers delegate business logic to service and repository layers while enforcing tenant-scoped authentication via the `auth` dependency.

## Public surface

- `router`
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
- `root`
- `health_check`

## Collaborators

- `auth`
- `models.agent_registry`
- `models.chat_completion`
- `models.evaluation`
- `services.agent_registry_service`
- `services.manifest_transformer`
- `services.journey_builder_service`
- `services.redis_llm_cache_service`
- `services.evaluation_service`
- `repositories.tenant_config_repository`
- `utils.validation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This is the routers package initialization file that aggregates and re-exports the chat and healt… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | This file defines FastAPI router endpoints for managing agents in the registry, including CRUD op… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI routers for chat completion endpoints, including both standard and s… | `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, … (+2) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | This file defines the FastAPI router for evaluation-related endpoints. It provides an API endpoin… | `get_evaluation` |
| `src/reinvention_ai_integration_hub/routers/health.py` | This file provides health check and service information endpoints for the AI Integration Hub API.… | `router`, `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | Provides a FastAPI router endpoint for listing available AI models. It fetches tenant-specific mo… | `list_models` |

---

See also: [Modules index](index.md) — every module in this run.
