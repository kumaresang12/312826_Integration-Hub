# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module defines the FastAPI HTTP layer for the Execution Service, exposing the entire journey execution lifecycle across eight routers. It exports a public surface of 21 symbols, including `router`, `create_journey`, `execute_journey_stream`, `send_journey_input`, and `update_step_output`, each mapping an HTTP endpoint to an orchestration concern. The module validates incoming requests, authenticates via the `auth` collaborator's token claims, then delegates to `execution_service.services.journey_store` for persistence and `execution_service.core.temporal_client` to initiate or signal Temporal workflows. Event streams are formatted through `execution_service.executor.event_formatter` and normalized via `execution_service.executor.normalizer`, ensuring a consistent SSE contract to clients.

Despite a fan-in of zero and fan-out of zero—indicating no direct module-level imports from or to other modules—the router layer couples to ten collaborators, making it a high-responsibility boundary between HTTP and orchestration logic. The public surface includes lifecycle endpoints (`journeys.py`), streaming execution (`execute.py`, `stream.py`), input signaling for resume, pause, and HITL (`input.py`), planning management (`planning.py`), step-level inspection (`steps.py`), context aggregation for Workflow Ask Mode (`context.py`), and health checks (`health.py`). This breadth of responsibilities, concentrated in a single module, suggests the router acts as a composition root for request handling, though the zero fan-in implies no other module imports these endpoints—likely because FastAPI wires them at application startup.

For a full file listing and per-file purpose statements, see the **Codebase Guide** entry for `src/execution_service/routers`.

_Domain hint: `Workflow/journey execution orchestration API (agentic workflow execution service)`_

## Responsibility

Defines the FastAPI HTTP layer for the Execution Service, exposing routers for the full journey execution lifecycle: creating and querying journeys (`journeys.py`), initiating streamed executions over SSE (`execute.py`, `stream.py`), sending input signals such as resume/pause/approval/HITL (`input.py`), managing planning phases including attach/approve/reject/replan (`planning.py`), retrieving and updating individual step results (`steps.py`), fetching aggregated execution context for Workflow Ask Mode (`context.py`), and health checks (`health.py`). Endpoints validate requests, authenticate via token claims, and delegate to the `JourneyStoreService` and Temporal workflow client to orchestrate execution, streaming events formatted via the executor's event formatter.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 21 symbol(s) |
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
- `event_stream`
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
