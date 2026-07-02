# Module — `src/execution_service/routers`

_Domain hint: `Workflow/journey execution orchestration API (agentic execution service with human-in-the-loop planning)`_

## Responsibility

Defines the FastAPI HTTP router layer for the execution service, exposing REST and SSE endpoints for the full journey workflow lifecycle: creating and managing journeys (`journeys.py`), executing them with streaming (`execute.py`, `stream.py`), handling human-in-the-loop input/approval signals (`input.py`), managing planning states (`planning.py`), retrieving and updating step results (`steps.py`), fetching execution context (`context.py`), and reporting service health (`health.py`). It authenticates requests, validates payloads via `execution_service.utils.validation`, delegates persistence to `execution_service.services.journey_store`, and coordinates workflow execution through `execution_service.core.temporal_client` and `execution_service.executor` components (event formatting, normalization, models).

## Public surface

- `router`
- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `execute_journey_stream`
- `send_journey_input`
- `get_workflow_context`
- `get_step_result`
- `update_step_output`
- `stream_journey_events`
- `attach_plan`
- `approve_plan`
- `reject_plan`
- `reject_for_replan`
- `update_thinking_state`
- `set_indicative_context`
- `complete_planning`
- `health_check`

## Collaborators

- `execution_service.services.journey_store`
- `execution_service.core.temporal_client`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `execution_service.executor.models`
- `execution_service.models.requests`
- `execution_service.models.responses`
- `execution_service.utils.validation`
- `auth`
- `utils.control_team_event_emitter`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/__init__.py` | This is an initialization file for the routers package within the execution_service module. It se… | — |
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
