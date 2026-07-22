# Module — `src/execution_service/routers`

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

Defines the FastAPI HTTP routing layer for the execution service, exposing endpoints for journey lifecycle management (create/get/update/cancel), execution with SSE streaming, input signaling (resume/pause/approval/HITL), planning phase transitions, step result retrieval/updates, workflow context aggregation for Ask Mode Q&A, and service health checks. Routers validate incoming requests, enforce authentication, and delegate to journey store services, Temporal execution clients, and event formatters, while formatting outbound events as Server-Sent Events for real-time client consumption.

## Public surface

- `router`
- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `execute_journey_stream`
- `send_journey_input`
- `stream_journey_events`
- `get_workflow_context`
- `get_step_result`
- `update_step_output`
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `health_check`

## Collaborators

- `execution_service.models.requests`
- `execution_service.models.responses`
- `execution_service.services.journey_store`
- `execution_service.core.temporal_client`
- `execution_service.core.finalize_execution`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.utils.validation`
- `auth`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/context.py` | Provides a FastAPI router endpoint for retrieving workflow execution context, aggregating journey… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | This file implements the execution endpoint router for the execution service, providing SSE-based… | `execute_journey_stream`, `event_stream`, `_get_execution_client`, … (+3) |
| `src/execution_service/routers/health.py` | Provides a health check REST endpoint for the Execution Service. Returns service status and valid… | `health_check` |
| `src/execution_service/routers/input.py` | This file defines a FastAPI router for sending input signals (resume, pause, approval, HITL respo… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | Defines the FastAPI router for journey execution endpoints (create, get state, get payload, updat… | `router`, `create_journey`, `get_journey_state`, … (+3) |
| `src/execution_service/routers/planning.py` | Provides FastAPI endpoints for managing journey planning lifecycle, including attaching plans, ap… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | Defines API router endpoints for managing individual steps within journeys, including retrieving… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | This file provides a FastAPI router endpoint for streaming real-time journey execution events via… | `stream_journey_events`, `event_stream`, `_format_event` |

---

See also: [Modules index](index.md) — every module in this run.
