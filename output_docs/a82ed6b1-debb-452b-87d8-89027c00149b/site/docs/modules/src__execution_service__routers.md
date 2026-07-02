# Module — `src/execution_service/routers`

_Domain hint: `Workflow/journey execution orchestration API (agentic AI or human-in-the-loop task automation)`_

## Responsibility

Defines the FastAPI HTTP/SSE API layer for the Execution Service, exposing REST endpoints for the full journey execution lifecycle: journey CRUD (`journeys.py`), plan attachment and approval workflow (`planning.py`), step result retrieval and updates (`steps.py`), human-in-the-loop input/approval/control signals (`input.py`), workflow context aggregation for LLM Q&A (`context.py`), health checks (`health.py`), and two SSE streaming endpoints — one that initiates execution via a Temporal client and streams events (`execute.py`), and one read-only observer stream (`stream.py`). Routers validate requests, delegate to the `journey_store` service and Temporal execution client, inject user context into steps, and format workflow events for real-time client consumption.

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
- `_get_execution_client`
- `_format_event`

## Collaborators

- `execution_service.services.journey_store`
- `execution_service.core.temporal_client`
- `execution_service.models.requests`
- `execution_service.models.responses`
- `execution_service.utils.validation`
- `execution_service.executor.models`
- `execution_service.executor.event_formatter`
- `execution_service.executor.normalizer`
- `utils.control_team_event_emitter`
- `auth`
- `fastapi`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/execution_service/routers/context.py` | Provides a FastAPI router endpoint for retrieving comprehensive workflow context, including journ… | `get_workflow_context` |
| `src/execution_service/routers/execute.py` | This file implements the execution router for journey workflows, providing SSE-based streaming en… | `execute_journey_stream`, `event_stream`, `_get_execution_client`, … (+3) |
| `src/execution_service/routers/health.py` | Provides a health check endpoint for the Execution Service API router that verifies service avail… | `health_check` |
| `src/execution_service/routers/input.py` | Provides a FastAPI router endpoint for sending input, approvals, or control signals (resume/pause… | `send_journey_input` |
| `src/execution_service/routers/journeys.py` | This file defines the FastAPI router for journey execution endpoints, exposing REST APIs for crea… | `router`, `create_journey`, `get_journey_state`, … (+3) |
| `src/execution_service/routers/planning.py` | This file provides REST API endpoints for managing the lifecycle of journey plans, including atta… | `attach_plan`, `approve_plan`, `reject_plan`, … (+4) |
| `src/execution_service/routers/steps.py` | Provides API endpoints for retrieving and updating step execution results within journeys. Handle… | `get_step_result`, `update_step_output` |
| `src/execution_service/routers/stream.py` | Provides a streaming endpoint for observing real-time execution workflow events in SSE (Server-Se… | `stream_journey_events`, `event_stream`, `_format_event` |

---

See also: [Modules index](index.md) — every module in this run.
