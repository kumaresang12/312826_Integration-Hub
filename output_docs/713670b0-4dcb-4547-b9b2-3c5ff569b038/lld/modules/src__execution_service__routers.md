# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module serves as the HTTP API boundary for the Execution Service, exposing 19 public endpoints—including `create_journey`, `execute_journey_stream`, `attach_plan`, and `send_journey_input`—that manage workflow lifecycle, plan approval, and server-sent event streaming. This module exhibits zero fan-in at the architectural level, meaning no other module imports from it; it acts as a pure presentation layer that translates HTTP requests into calls against the service and executor tiers. With a fan-out of ten collaborators—spanning `execution_service.services.journey_store` for persistence, `execution_service.core.temporal_client` for orchestration, `execution_service.executor.event_formatter` and `execution_service.executor.normalizer` for data transformation, and the `auth` module for endpoint security—it orchestrates cross-cutting concerns without leaking domain logic into the router layer.

The public surface spans journey CRUD operations (`get_journey_state`, `update_journey`, `cancel_journey`), plan workflow endpoints (`approve_plan`, `reject_plan`), and real-time streaming primitives (`stream_journey_events`). All routes enforce authentication via a shared `auth` dependency, ensuring uniform access control across the API. The module composes FastAPI routers defined in files like `journeys.py`, `execute.py`, `context.py`, and `input.py`, each scoped to a cohesive slice of the API surface, with `health.py` providing service availability checks.

For the complete file inventory and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/execution_service/routers`.

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

Defines the HTTP API surface for the Execution Service via FastAPI routers, exposing endpoints for journey lifecycle management (create/read/update/cancel), plan attachment and approval, step result retrieval and updates, workflow context aggregation, human-in-the-loop input signaling, SSE-based execution streaming, and health checks. Coordinates with the JourneyStoreService for persistence, Temporal client for workflow orchestration, and executor components for event formatting and plan normalization, while enforcing authentication via an `auth` dependency across all endpoints.

## At a glance

| Dimension | Value |
|---|---|
| Files | 9 |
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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
