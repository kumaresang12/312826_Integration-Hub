# Module — `src/reinvention_ai_integration_hub/routers` (LLD)

The `src/reinvention_ai_integration_hub/routers` module serves as the HTTP API boundary for the multi-tenant AI integration hub, defining all FastAPI route handlers that translate inbound requests into service-layer calls. Its public surface exposes seventeen symbols—including `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, `invalidate_chat_cache`, and the full agent CRUD suite (`create_agent`, `update_agent_status`, `delete_agent`)—that collectively form the composition root where tenant authentication (via `auth`), request validation, and domain-model serialization converge. With zero fan-in and zero fan-out at the module level, this boundary sits at the application's edge, importing from eleven collaborators—`services.journey_builder_service`, `services.redis_llm_cache_service`, `services.agent_registry_service`, `repositories.tenant_config_repository`, and the relevant model packages—without being imported by any other modules in the system.

Six router files partition the endpoint surface by capability: `chat.py` orchestrates streaming and non-streaming completions alongside semantic cache invalidation, `agents.py` handles agent registry mutations, `evaluation.py` retrieves evaluation results, `models.py` lists tenant-scoped models, and `health.py` provides liveness metadata. Each router leans on tenant-based authentication dependencies and delegates all business logic downward, ensuring the HTTP layer remains a thin translation shell. The lack of inbound module dependencies confirms that this package functions as the intended entry point, though onboarding engineers should verify that no business logic has leaked into request handlers—composition roots are prone to accidental expansion when service orchestration grows complex.

Consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/routers` to see the six router files and their individual responsibilities.

_Domain hint: `AI/LLM integration hub — HTTP API layer for multi-tenant chat completions, agent management, and model orchestration`_

## Responsibility

Defines the FastAPI HTTP routing layer for the reinvention_ai_integration_hub service, exposing endpoints for chat completions (streaming, non-streaming, journey reconnection, and cache invalidation), agent registry CRUD operations, evaluation result retrieval, tenant-scoped model listing, and health/root service metadata. Acts as the entry-point boundary that wires incoming HTTP requests to underlying services (journey builder, agent registry, evaluation, semantic cache) with tenant-based authentication via `auth` dependencies.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
