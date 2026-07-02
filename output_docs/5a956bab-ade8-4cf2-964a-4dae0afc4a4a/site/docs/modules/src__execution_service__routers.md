# Module — `src/execution_service/routers`

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

Defines the HTTP/SSE API surface of the Execution Service via FastAPI routers, exposing endpoints for the full journey lifecycle: creation and state management (`journeys.py`), execution with streaming (`execute.py`, `stream.py`), input/approval signaling (`input.py`), planning state transitions (`planning.py`), step result retrieval and mutation (`steps.py`), workflow context aggregation for Ask Mode Q&A (`context.py`), and health checks (`health.py`). Routers validate incoming requests, enforce auth via token claims, delegate persistence to `JourneyStoreService`, and coordinate Temporal workflow execution through the execution client, streaming formatted events back to clients as SSE.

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

## Collaborators

- `execution_service.models.requests`
- `execution_service.models.responses`
- `execution_service.services.journey_store`
- `execution_service.core.temporal_client`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.utils.validation`
- `auth`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/context.py` | Provides an API endpoint for retrieving workflow execution context, including journey state, payl… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | This file provides FastAPI endpoints for executing journeys with real-time streaming, handling bo… | `execute_journey_stream`, `event_stream`, `_format_event`, … (+3) |
| `src/execution_service/routers/health.py` | Provides a health check endpoint for the execution service that verifies operational status and v… | `health_check` |
| `src/execution_service/routers/input.py` | This file provides a FastAPI router endpoint for sending input, approval, or pause/resume signals… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | Defines FastAPI router endpoints for managing journey workflow executions, including creating, up… | `router`, `create_journey`, `get_journey_state`, … (+3) |
| `src/execution_service/routers/planning.py` | Provides FastAPI router endpoints for managing planning lifecycle states of a journey, including… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | Defines FastAPI router endpoints for managing journey steps, including retrieving step results an… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | Provides a FastAPI router for streaming Server-Sent Events (SSE) of journey execution progress. P… | `stream_journey_events`, `event_stream`, `_format_event` |

---

See also: [Modules index](index.md) — every module in this run.
