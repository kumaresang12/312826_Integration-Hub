# Module — `src/reinvention_ai_integration_hub/routers` (LLD)

The `src/reinvention_ai_integration_hub/routers` module serves as the composition root for the platform's HTTP surface, assembling six FastAPI routers that expose chat completions with streaming (`chat.py`), agent registry CRUD (`agents.py`), evaluation retrieval (`evaluation.py`), tenant-aware model catalogs (`models.py`), and health endpoints (`health.py`). It exports a 15-symbol public surface including callable route functions (`chat_completions`, `get_agent`, `list_agents`) and the aggregated `router` object, which the main application mounts. With 11 collaborators spanning `auth`, `models.agent_registry`, `services.agent_registry_service`, `services.redis_llm_cache_service`, and `repositories.tenant_config_repository`, this module fans out broadly across the service and data layers but registers zero fan-in and zero fan-out at the module level, indicating it sits at the application boundary with no other modules depending on it.

Each router file handles authentication via the `auth` collaborator, validates inbound Pydantic request models (e.g. `models.chat_completion`, `AgentStatusUpdate`), and delegates to specialized services: `journey_builder_service` for streaming journey reconnection, `evaluation_service` for result lookup, `manifest_transformer` for model catalog proxying. The `__init__.py` aggregates only `chat` and `health` routers, suggesting that `agents`, `evaluation`, and `models` may be mounted separately or left optional in certain deployments. This design keeps side-effect initiation confined to the HTTP layer while business logic resides downstream, maintaining clear separation between protocol handling and domain operations.

For file-level detail including route signatures, authentication integration, and streaming mechanics, consult the Codebase Guide entry for `src/reinvention_ai_integration_hub/routers`.

_Domain hint: `AI/LLM integration platform HTTP API layer (chat completions, agent registry, model catalog, evaluation)`_

## Responsibility

Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing REST endpoints across several domains: chat completions with semantic caching and streaming support (`chat.py`), agent registry CRUD and status management (`agents.py`), evaluation result retrieval (`evaluation.py`), model listing with tenant-aware allowlists proxying to LiteLLM (`models.py`), and service health/root informational endpoints (`health.py`). Each router handles authentication, request validation, and delegates business logic to underlying services and repositories. The package `__init__.py` aggregates `chat` and `health` routers for consumption by the main application entry point.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 15 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
