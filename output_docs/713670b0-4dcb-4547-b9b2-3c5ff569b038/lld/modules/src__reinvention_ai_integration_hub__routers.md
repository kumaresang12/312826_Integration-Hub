# Module — `src/reinvention_ai_integration_hub/routers` (LLD)

The `src/reinvention_ai_integration_hub/routers` module owns the FastAPI routing layer for the integration hub, exposing 15 public endpoints across six router files: `chat.py` for streaming and cached completions, `agents.py` for CRUD operations on the agent registry, `evaluation.py` for retrieving evaluation results, `models.py` for tenant-filtered model discovery, and `health.py` for service metadata. Every handler depends on the `auth` collaborator to enforce tenant-scoped access, then delegates to domain services like `services.agent_registry_service`, `services.redis_llm_cache_service`, and `repositories.tenant_config_repository`. The module's fan-in is zero—no other module imports from it—placing it at the application boundary where HTTP requests enter the system.

This design maintains clean layering: routers never implement business logic, instead composing calls to eleven collaborators that include models (`models.chat_completion`, `models.agent_registry`, `models.evaluation`), services (`services.manifest_transformer`, `services.journey_builder_service`, `services.evaluation_service`), and repositories (`repositories.tenant_config_repository`). The public surface includes both the top-level `router` object for FastAPI mounting and individual endpoint functions like `chat_completions_stream`, `list_agents`, and `invalidate_chat_cache`, supporting both programmatic testing and framework integration. Exported data classes such as `AgentStatusUpdate` let consumers construct requests without importing model definitions directly.

For the six files inside this module and their individual responsibilities, see the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/routers`.

_Domain hint: `AI/LLM integration platform API layer (multi-tenant chat, agent registry, and model orchestration)`_

## Responsibility

This module defines the FastAPI routing layer for the reinvention AI integration hub, exposing HTTP endpoints for the application's core capabilities. It aggregates routers for chat completions (with Redis semantic caching and streaming support), agent registry CRUD operations, evaluation result retrieval, model listing (with tenant allowlist and LiteLLM proxy fallback), and service health/metadata checks. Handlers delegate business logic to service and repository layers while enforcing tenant-scoped authentication via the `auth` dependency.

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
| `src/reinvention_ai_integration_hub/routers/__init__.py` | This is the routers package initialization file that aggregates and re-exports the chat and healt… | `chat`, `health` |
| `src/reinvention_ai_integration_hub/routers/agents.py` | This file defines FastAPI router endpoints for managing agents in the registry, including CRUD op… | `AgentStatusUpdate`, `get_agent`, `list_agents`, … (+3) |
| `src/reinvention_ai_integration_hub/routers/chat.py` | This file implements FastAPI routers for chat completion endpoints, including both standard and s… | `chat_completions`, `chat_completions_stream`, `reconnect_journey_stream`, … (+2) |
| `src/reinvention_ai_integration_hub/routers/evaluation.py` | This file defines the FastAPI router for evaluation-related endpoints. It provides an API endpoin… | `get_evaluation` |
| `src/reinvention_ai_integration_hub/routers/health.py` | This file provides health check and service information endpoints for the AI Integration Hub API.… | `router`, `root`, `health_check` |
| `src/reinvention_ai_integration_hub/routers/models.py` | Provides a FastAPI router endpoint for listing available AI models. It fetches tenant-specific mo… | `list_models` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
