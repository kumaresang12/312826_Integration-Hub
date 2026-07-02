# Module — `src/reinvention_ai_integration_hub/routers` (LLD)

The `src/reinvention_ai_integration_hub/routers` module serves as the FastAPI HTTP routing layer for a multi-tenant AI integration hub, exposing fourteen public symbols including the main `router` instance, endpoint handlers like `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, and agent CRUD functions (`create_agent`, `update_agent_status`), alongside the `AgentStatusUpdate` model. With zero fan-in and zero fan-out at the module level, this is a composition root—no other modules depend on it, yet it depends on eleven collaborators spanning auth enforcement, service orchestration (`services.journey_builder_service`, `services.redis_llm_cache_service`, `services.agent_registry_service`), and domain models (`models.chat_completion`, `models.agent_registry`). Each router file delegates business logic downstream while the package aggregates routes into a single `router` object for mounting in the application entry point.

The public surface reflects the domain breadth: chat endpoints handle streaming responses and semantic caching invalidation, agent endpoints manage registry state and status transitions, and `list_models` queries tenant-scoped model availability with LiteLLM proxy fallback. The collaborator set reveals a clear layering—routers call services (`services.manifest_transformer`, `services.evaluation_service`), repositories (`repositories.tenant_config_repository`), and the `auth` module—but are never imported by other modules, confirming their boundary role. This composition root pattern simplifies request flow tracing but couples the HTTP surface tightly to the service tier; any upstream API contract change ripples through multiple files in this directory.

For a file-level breakdown of the six router modules—including `chat.py`, `agents.py`, and `models.py`—consult the **Codebase Guide** entry for this module.

_Domain hint: `AI/LLM integration hub — HTTP API layer for multi-tenant chat completion, agent registry, and model management`_

## Responsibility

Defines the FastAPI HTTP routing layer for the Reinvention AI Integration Hub, exposing endpoints for chat completions (with streaming, semantic caching, and journey reconnection), agent registry CRUD and status management, evaluation result retrieval, tenant-scoped model listing (with LiteLLM proxy fallback), and service health/metadata checks. Each router delegates business logic to the corresponding service or repository layer while enforcing tenant-based authentication.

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
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This file serves as the router package initializer for the Reinvention AI Integration Hub. It agg… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | Defines FastAPI router endpoints for managing AI agents in the registry, including CRUD operation… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI router endpoints for chat completion operations, including streaming… | `router`, `chat_completions`, `chat_completions_stream`, … (+2) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | This file defines the FastAPI router for evaluation endpoints. It provides REST API endpoints to… | `router` |
| `src/reinvention_ai_integration_hub/routers/health.py` | Provides health check and API information endpoints for the service. Exposes root endpoint with s… | `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | This file defines API router endpoints for listing AI models available to tenants. It retrieves m… | `list_models`, `router` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
