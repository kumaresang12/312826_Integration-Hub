# Module — `src/execution_service/routers`

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

Defines the HTTP API surface for the Execution Service via FastAPI routers, exposing endpoints for journey lifecycle management (create/read/update/cancel), plan attachment and approval, step result retrieval and updates, workflow context aggregation, human-in-the-loop input signaling, SSE-based execution streaming, and health checks. Coordinates with the JourneyStoreService for persistence, Temporal client for workflow orchestration, and executor components for event formatting and plan normalization, while enforcing authentication via an `auth` dependency across all endpoints.

## Public surface

- `create_journey`
- `get_journey_state`
- `get_journey_payload`
- `update_journey`
- `cancel_journey`
- `get_workflow_context`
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
| `src/execution_service/routers/__init__.py` | This is an __init__.py file that marks the routers directory as a Python package. It appears to b… | — |
| `src/execution_service/routers/context.py` | Provides a FastAPI router endpoint that returns comprehensive workflow context for a journey, inc… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | This file implements the journey execution router for streaming execution of journeys via Server-… | `execute_journey_stream`, `event_stream`, `_format_event`, … (+3) |
| `src/execution_service/routers/health.py` | Provides a health check endpoint for the Execution Service that verifies service availability and… | `health_check` |
| `src/execution_service/routers/input.py` | Provides a FastAPI router endpoint for sending input signals (resume, pause, approval, HITL tool… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | Defines FastAPI router endpoints for journey lifecycle management (create, read, update, cancel).… | `create_journey`, `get_journey_state`, `get_journey_payload`, … (+2) |
| `src/execution_service/routers/planning.py` | Defines FastAPI router endpoints for plan lifecycle management in journey execution, including at… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | Defines API router endpoints for managing step operations within journeys, including retrieving s… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | Provides a FastAPI router endpoint for streaming real-time journey execution events via Server-Se… | `stream_journey_events` |

---

See also: [Modules index](index.md) — every module in this run.
