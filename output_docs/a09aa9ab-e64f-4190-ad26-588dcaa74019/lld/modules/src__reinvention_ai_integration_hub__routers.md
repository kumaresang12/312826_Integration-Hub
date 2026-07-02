# Module — `src/reinvention_ai_integration_hub/routers` (LLD)

The `src/reinvention_ai_integration_hub/routers` module defines the FastAPI HTTP routing layer for the AI integration hub, exposing 17 public endpoints across six router files: `chat_completions` and `chat_completions_stream` for synchronous and streaming completions, `reconnect_journey_stream` for session recovery, agent lifecycle operations (`list_agents`, `get_agent`, `create_agent`), and tenant-scoped model discovery via `list_models`. This module has zero fan-in and zero fan-out, placing it as the composition root—it aggregates downstream collaborators without being imported by any upstream code. It delegates to eleven distinct collaborators spanning services (`journey_builder_service`, `redis_llm_cache_service`, `agent_registry_service`, `manifest_transformer`, `evaluation_service`), repositories (`tenant_config_repository`), models (`chat_completion`, `agent_registry`, `evaluation`), and the `auth` module.

The public surface reflects clean separation: `chat.py` handles chat endpoints, `agents.py` manages CRUD, `evaluation.py` exposes `get_evaluation`, `models.py` provides tenant model catalogs, and `health.py` supplies informational checks. The router package's role as the sole entry point means changes here ripple through all HTTP clients, but the tight coupling to service and repository layers remains explicit—each endpoint function call chains directly to a service collaborator rather than orchestrating complex workflows internally. No files in this module are degraded, and the absence of dependent modules confirms its composition-root status.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/routers`.

_Domain hint: `AI/LLM integration hub — HTTP API layer for multi-tenant chat completions, agent registry, and model orchestration`_

## Responsibility

Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub application, exposing endpoints for chat completions (streaming, non-streaming, journey reconnection, cache invalidation), agent lifecycle management (CRUD with tenant-based access), evaluation result retrieval, tenant-scoped model listing, and health/root informational checks. The package aggregates individual router modules and delegates business logic to underlying services, repositories, and auth utilities.

## At a glance

| Dimension | Value |
|---|---|
| Files | 6 |
| Public surface | 17 symbol(s) |
| Collaborators | 11 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
