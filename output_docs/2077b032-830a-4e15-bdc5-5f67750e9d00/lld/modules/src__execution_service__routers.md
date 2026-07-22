# Module — `src/execution_service/routers` (LLD)

The `src/execution_service/routers` module implements the HTTP contract for the execution service, exposing a public surface of 20 FastAPI route handlers across six specialized router files. This module serves as the composition root for the service's API layer, orchestrating calls to eleven collaborators including `execution_service.services.journey_store`, `execution_service.core.temporal_client`, and `execution_service.executor.event_formatter`. The routers transform inbound HTTP requests (validated via `execution_service.utils.validation` and authenticated via `auth`) into domain operations, then serialize responses—with `execute.py` and `input.py` implementing Server-Sent Events streams for real-time execution telemetry.

Fan-in and fan-out both register as zero, signaling that no other module in the codebase directly imports these route handlers; the public surface is consumed solely through the HTTP boundary, not by internal Python imports. The eleven collaborators span request/response models (`execution_service.models.requests`, `execution_service.models.responses`), storage primitives (`journey_store`), Temporal orchestration (`temporal_client`, `finalize_execution`), executor subsystems (`executor.models`, `event_formatter`, `normalizer`), and shared utilities. This tight coupling to domain-specific services means changes to journey lifecycle semantics or execution event schemas will cascade through multiple router files—`journeys.py`, `execute.py`, `input.py`, and `context.py` in particular.

For the eight files that implement this routing surface—including `planning.py` for plan transitions and `health.py` for service readiness—consult the Codebase Guide entry for `src/execution_service/routers`, which enumerates each router's endpoint responsibilities and their collaborator dependencies.

_Domain hint: `Workflow/journey execution orchestration API layer`_

## Responsibility

Defines the FastAPI HTTP routing layer for the execution service, exposing endpoints for journey lifecycle management (create/get/update/cancel), execution with SSE streaming, input signaling (resume/pause/approval/HITL), planning phase transitions, step result retrieval/updates, workflow context aggregation for Ask Mode Q&A, and service health checks. Routers validate incoming requests, enforce authentication, and delegate to journey store services, Temporal execution clients, and event formatters, while formatting outbound events as Server-Sent Events for real-time client consumption.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 20 symbol(s) |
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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__execution_service__routers.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
