# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module defines the public HTTP and Server-Sent Events API surface of the Execution Service, exposing 19 endpoints that orchestrate the full journey workflow lifecycle—from creation and state retrieval through streaming execution, input signaling, and planning approval. This module sits at the service boundary: it validates incoming requests against `execution_service.models.requests`, enforces authentication via the `auth` collaborator's token claims, and delegates persistence to `execution_service.services.journey_store` while coordinating Temporal workflow execution through `execution_service.core.temporal_client`. Zero fan-in from other modules signals this is a composition root; its ten collaborators span domain models, execution engine components (`execution_service.executor.event_formatter`, `execution_service.executor.normalizer`), and cross-cutting concerns like `utils.control_team_event_emitter`.

The public surface—functions like `create_journey`, `execute_journey_stream`, `send_journey_input`, and `approve_plan`—maps directly to FastAPI route handlers spread across eight purpose-built files (`journeys.py`, `execute.py`, `stream.py`, `input.py`, `planning.py`, `steps.py`, `context.py`, `health.py`). Each router handles a distinct slice of the journey lifecycle: `execute.py` streams formatted events back to clients via SSE, `planning.py` manages attach/approve/reject transitions for plan state, and `context.py` retrieves aggregated workflow context for Ask Mode Q&A. The module's fan-out to `execution_service.executor.normalizer` and `execution_service.utils.validation` reflects its role in sanitizing and validating data at the service edge before it reaches the execution engine or persistence layer.

For the files composing this module and their individual responsibilities, consult the Codebase Guide entry for `src/execution_service/routers`.

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

Defines the HTTP/SSE API surface of the Execution Service via FastAPI routers, exposing endpoints for the full journey lifecycle: creation and state management (`journeys.py`), execution with streaming (`execute.py`, `stream.py`), input/approval signaling (`input.py`), planning state transitions (`planning.py`), step result retrieval and mutation (`steps.py`), workflow context aggregation for Ask Mode Q&A (`context.py`), and health checks (`health.py`). Routers validate incoming requests, enforce auth via token claims, delegate persistence to `JourneyStoreService`, and coordinate Temporal workflow execution through the execution client, streaming formatted events back to clients as SSE.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 19 symbol(s) |
| Collaborators | 10 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `execute_journey_stream`
- `stream_journey_events`
- `send_journey_input`
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `get_step_result`
- `update_step_output`
- `get_workflow_context`
- `health_check`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/context.py` | Provides an API router for retrieving workflow execution context in Workflow Ask Mode Q&A, aggreg… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | This file implements the journey execution router for FastAPI, providing SSE-streaming endpoints… | `execute_journey_stream`, `event_stream`, `_format_event`, … (+3) |
| `src/execution_service/routers/health.py` | Provides a health check endpoint for the Execution Service that verifies the service is operation… | `health_check` |
| `src/execution_service/routers/input.py` | This file defines a FastAPI router endpoint for sending input, approvals, or control signals (res… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | Defines FastAPI router endpoints for managing journey workflow lifecycle: create, retrieve state/… | `create_journey`, `get_journey_state`, `get_journey_payload`, … (+2) |
| `src/execution_service/routers/planning.py` | Provides FastAPI router endpoints for managing the planning lifecycle of journeys, including atta… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | Provides API endpoints for retrieving and updating step execution results within journeys. Handle… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | This file provides a FastAPI router endpoint for streaming real-time journey execution events as… | `stream_journey_events`, `event_stream`, `_format_event` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
