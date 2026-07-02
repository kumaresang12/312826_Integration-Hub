# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module serves as the HTTP entrypoint for the Execution Service, binding FastAPI routes to the underlying workflow orchestration layer. Its public surface exports a dozen handler functions—`create_journey`, `get_journey_state`, `execute_journey_stream`, `send_journey_input`, `attach_plan`, and others—that together cover the full journey lifecycle from creation through cancellation and step-level introspection. Each handler validates inbound trace and transaction identifiers, extracts token claims via the `auth` collaborator, then delegates domain operations to `execution_service.services.journey_store` and `execution_service.core.temporal_client` while formatting responses with models from `execution_service.models.responses` and `execution_service.executor.event_formatter`.

Fan-out reaches ten collaborators spanning request validation (`execution_service.utils.validation`), normalizer logic (`execution_service.executor.normalizer`), and external observability (`utils.control_team_event_emitter`), yet the module itself has zero fan-in from other modules—indicating it sits at the composition root and is wired directly into the application entrypoint. This isolation simplifies integration testing but means architectural errors here propagate downstream unchecked. The absence of dependent modules suggests either a small codebase or that this router package is consumed outside the module graph (likely imported by a top-level FastAPI app factory).

For the complete file inventory—including `execute.py`, `stream.py`, `input.py`, `planning.py`, `steps.py`, `context.py`, and `health.py`—consult the Codebase Guide entry for `src/execution_service/routers`.

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

This module defines the FastAPI HTTP layer for the Execution Service, exposing REST and Server-Sent Events endpoints for the full journey execution lifecycle. It provides routes for creating/updating/cancelling journeys (`journeys.py`), streaming execution events (`execute.py`, `stream.py`), sending input signals like resume/pause/approval/HITL (`input.py`), managing planning phase state including plan attach/approve/reject (`planning.py`), retrieving and updating individual step results (`steps.py`), fetching aggregated workflow context for Ask Mode Q&A (`context.py`), and health checks (`health.py`). Handlers validate incoming requests (trace IDs, transaction IDs, product callers), authenticate via token claims, and delegate to the `JourneyStoreService` singleton and Temporal workflow client, formatting execution events for SSE clients.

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
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `get_workflow_context`
- `health_check`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/__init__.py` | This is an initialization file for the routers package within the execution service. It serves as… | — |
| `src/execution_service/routers/context.py` | Provides a FastAPI router endpoint for retrieving workflow execution context, aggregating journey… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | This file implements the main FastAPI execution endpoint for streaming journey execution via Serv… | `execute_journey_stream`, `event_stream` |
| `src/execution_service/routers/health.py` | Provides a health check REST endpoint for the Execution Service. Returns service status and valid… | `health_check` |
| `src/execution_service/routers/input.py` | This file defines a FastAPI router for sending input signals (resume, pause, approval, HITL respo… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | Defines the FastAPI router for journey execution endpoints (create, get state, get payload, updat… | `router`, `create_journey`, `get_journey_state`, … (+3) |
| `src/execution_service/routers/planning.py` | Provides FastAPI endpoints for managing journey planning lifecycle, including attaching plans, ap… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | Defines API router endpoints for managing individual steps within journeys, including retrieving… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | This file provides a FastAPI router endpoint for streaming real-time journey execution events via… | `stream_journey_events`, `event_stream`, `_format_event` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
