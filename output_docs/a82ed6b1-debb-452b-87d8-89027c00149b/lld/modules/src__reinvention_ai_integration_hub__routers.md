# Module — `src/reinvention_ai_integration_hub/routers` (LLD)

The `src/reinvention_ai_integration_hub/routers` module serves as the composition root for the FastAPI application, binding HTTP endpoints to the orchestration and persistence layers below. Its 14-symbol public surface includes the top-level `router` object alongside route handlers for chat completions (`chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`), agent registry CRUD (`list_agents`, `create_agent`, `update_agent_status`), and auxiliary endpoints for cache invalidation and model enumeration. Every inbound request passes through this layer for tenant authentication before delegation, making it the sole public API boundary and a high fan-out point that coordinates eleven collaborators—`auth`, five service modules (`agent_registry_service`, `journey_builder_service`, `redis_llm_cache_service`, `evaluation_service`, `manifest_transformer`), one repository (`tenant_config_repository`), and three model namespaces. The zero-fan-in characteristic signals that no internal module depends on routers, which is correct for a web layer; conversely, the effective fan-out of eleven underscores its role as the dependency injector that glues domain logic to transport.

Because this module has no dependents within the codebase, changes here ripple only to external API consumers, simplifying versioning but requiring careful attention to contract stability—altering a route signature or adding middleware affects tenant integrations directly. The six constituent files (`agents.py`, `chat.py`, `evaluation.py`, `health.py`, `models.py`, and `__init__.py`) partition the surface by resource concern, keeping route definitions co-located with their Pydantic schemas (e.g., `AgentStatusUpdate`) and avoiding a monolithic router file. For a detailed file inventory and intra-module layout, consult the Codebase Guide entry for this module.

_Domain hint: `AI/LLM integration platform — multi-tenant API gateway for chat completions, agent registry, and model orchestration`_

## Responsibility

Defines the FastAPI HTTP routing layer for the AI Integration Hub, exposing endpoints for chat completions (standard, streaming, and journey reconnection with Redis-backed semantic caching), agent registry CRUD and status management, model listing (via tenant allowlist or LiteLLM proxy), evaluation result retrieval, and health/service-info checks. Acts as the entry-point web layer that authenticates tenants and delegates to underlying services (agent_registry_service, journey_builder_service, redis_llm_cache_service, evaluation_service, manifest_transformer) and repositories (tenant_config_repository).

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 14 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
