# Module — `src/reinvention_ai_integration_hub/routers`

_Domain hint: `AI/LLM integration platform HTTP API layer (chat completions, agent registry, model catalog, evaluation)`_

## Responsibility

Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing REST endpoints across several domains: chat completions with semantic caching and streaming support (`chat.py`), agent registry CRUD and status management (`agents.py`), evaluation result retrieval (`evaluation.py`), model listing with tenant-aware allowlists proxying to LiteLLM (`models.py`), and service health/root informational endpoints (`health.py`). Each router handles authentication, request validation, and delegates business logic to underlying services and repositories. The package `__init__.py` aggregates `chat` and `health` routers for consumption by the main application entry point.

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
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This file serves as the package initializer for the routers module, aggregating and exposing rout… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | Provides FastAPI router endpoints for managing agents in the registry, including CRUD operations… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI routers for chat completion endpoints with semantic caching support.… | `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, … (+2) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | Provides FastAPI router endpoints for evaluation-related operations. Exposes a GET endpoint to re… | `get_evaluation` |
| `src/reinvention_ai_integration_hub/routers/health.py` | This file defines health check and root informational endpoints for the AI Integration Hub API. I… | `router`, `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | This file defines a FastAPI router endpoint for retrieving available AI models. It fetches models… | `list_models`, `router` |

---

See also: [Modules index](index.md) — every module in this run.
