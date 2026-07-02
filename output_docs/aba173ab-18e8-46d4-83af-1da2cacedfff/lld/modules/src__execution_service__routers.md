# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module serves as the composition root for the Execution Service's FastAPI application, exposing the full HTTP/SSE surface for journey execution orchestration. Its public surface includes `router` (the composed FastAPI router instance), lifecycle endpoints like `create_journey` and `cancel_journey`, and two streaming primitives: `execute_journey_stream` (which initiates Temporal workflow execution) and `stream_journey_events` (a read-only observer). With a fan-in of zero, no upstream modules consume this layer — it exists to be mounted directly by the FastAPI application — yet it fans out to 11 collaborators, pulling in `execution_service.services.journey_store` for persistence, `execution_service.core.temporal_client` for workflow dispatch, `execution_service.executor.event_formatter` and `execution_service.executor.normalizer` for real-time event shaping, `utils.control_team_event_emitter` for cross-service signaling, and `auth` for request validation.

Each of the eight router files encapsulates a slice of the API contract: `journeys.py` for CRUD, `planning.py` for plan attachment and approval workflow, `steps.py` for step result retrieval and updates, `input.py` for human-in-the-loop control signals, `context.py` for workflow context aggregation, `health.py` for service readiness, and the two SSE endpoints in `execute.py` and `stream.py`. The module validates inbound `execution_service.models.requests`, delegates side effects to services and the Temporal client, then returns `execution_service.models.responses` or streams formatted events. As the sole adapter between external HTTP clients and the execution domain, this module's clarity determines how easily operators can trace request flows through the service stack.

For a file-by-file breakdown of routers and their handler responsibilities, see the **Codebase Guide** entry for `src/execution_service/routers`.

_Domain hint: `Workflow/journey execution orchestration API (agentic AI or human-in-the-loop task automation)`_

## Responsibility

Defines the FastAPI HTTP/SSE API layer for the Execution Service, exposing REST endpoints for the full journey execution lifecycle: journey CRUD (`journeys.py`), plan attachment and approval workflow (`planning.py`), step result retrieval and updates (`steps.py`), human-in-the-loop input/approval/control signals (`input.py`), workflow context aggregation for LLM Q&A (`context.py`), health checks (`health.py`), and two SSE streaming endpoints — one that initiates execution via a Temporal client and streams events (`execute.py`), and one read-only observer stream (`stream.py`). Routers validate requests, delegate to the `journey_store` service and Temporal execution client, inject user context into steps, and format workflow events for real-time client consumption.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 22 symbol(s) |
| Collaborators | 11 |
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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
