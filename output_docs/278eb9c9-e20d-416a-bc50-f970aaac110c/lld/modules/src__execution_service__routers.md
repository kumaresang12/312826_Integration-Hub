# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module serves as the HTTP composition root for the Execution Service, exposing twenty distinct endpoints (including `create_journey`, `execute_journey_stream`, `send_journey_input`, and `get_workflow_context`) that together provide a complete REST and SSE interface for Temporal-backed journey orchestration. Its public surface spans seven router files—`journeys.py` for CRUD, `execute.py` and `stream.py` for workflow streaming, `steps.py` for step-level operations, `input.py` for approval signaling, `context.py` for workflow context retrieval, and `health.py` for readiness checks—each tightly coupled to a narrow slice of collaborators. The module fans out to ten dependencies: `execution_service.services.journey_store` for persistence, `execution_service.core.temporal_client` for workflow dispatch, executor utilities like `execution_service.executor.event_formatter` and `execution_service.executor.normalizer`, request/response models from `execution_service.models`, `execution_service.utils.validation` for schema enforcement, `auth` for authentication middleware, and `utils.control_team_event_emitter` for telemetry.

Despite zero measured fan-in—suggesting this module is the sole HTTP entry point into the execution subsystem—its sprawling collaborator list and the presence of nine files indicate a wide side-effect surface that may complicate testing and deployment. The routers delegate orchestration logic downstream but remain responsible for request unmarshaling, authentication, and streaming protocol management, concentrating all HTTP concerns in a single layer. For detailed file-by-file breakdowns and usage patterns, consult the Codebase Guide entry for `src/execution_service/routers`, which enumerates all nine files and their specific routing responsibilities.

_Domain hint: `AI workflow/journey execution orchestration (Temporal-backed agent execution service)`_

## Responsibility

This module defines the FastAPI HTTP layer for the Execution Service, exposing REST and Server-Sent Event (SSE) endpoints that orchestrate the full journey execution lifecycle. It aggregates routers for health checks, journey CRUD (`journeys.py`), planning phases (`planning.py`), workflow execution with streaming (`execute.py`, `stream.py`), step-level operations (`steps.py`), input/approval signaling (`input.py`), and workflow context retrieval (`context.py`). Routers delegate business logic to services like `JourneyStoreService`, the Temporal client, and executor utilities (normalizer, event formatter), while enforcing authentication via `auth` and request validation via `execution_service.utils.validation`.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
| Public surface | 20 symbol(s) |
| Collaborators | 10 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `router`
- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `execute_journey_stream`
- `stream_journey_events`
- `send_journey_input`
- `get_step_result`
- `update_step_output`
- `get_workflow_context`
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `health_check`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/__init__.py` | This is an initialization file for the routers package within the execution_service module. It se… | — |
| `src/execution_service/routers/context.py` | This file provides a router endpoint for retrieving comprehensive workflow context for journeys,… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | Provides a FastAPI router endpoint to execute journeys with real-time server-sent event (SSE) str… | `execute_journey_stream`, `event_stream`, `_get_execution_client`, … (+3) |
| `src/execution_service/routers/health.py` | Provides a health check router for the Execution Service with an endpoint that returns the servic… | `health_check` |
| `src/execution_service/routers/input.py` | Defines a FastAPI router endpoint for sending input (approvals, tool responses, or control signal… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | Defines FastAPI router endpoints for journey lifecycle management (create, read, update, cancel).… | `router`, `create_journey`, `get_journey_state`, … (+3) |
| `src/execution_service/routers/planning.py` | Provides REST API endpoints for managing journey planning lifecycle, including attaching plans, a… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | This file defines FastAPI router endpoints for managing individual step operations within journey… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | This file provides a streaming router endpoint for real-time Server-Sent Events (SSE) of journey… | `stream_journey_events`, `event_stream`, `_format_event` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
