# Module — `src/reinvention_ai_integration_hub/utils` (LLD)

The `src/reinvocation_ai_integration_hub/utils` module carries cross-cutting observability and request hygiene responsibilities for the Integration Hub. Its public surface exposes twelve event-emission helpers—`emit_journey_execution_started_event`, `emit_step_execution_failed_event`, `emit_http_error_event`, and their lifecycle counterparts—that publish Control Team events to Kafka with trace and JWT context propagated via `contextvars`. Alongside observability, the module validates and sanitizes HTTP header identifiers (`trace_id`, `transaction_id`, `product_caller`) used by API layers upstream, ensuring consistent telemetry correlation across the service. The implementation delegates to two external collaborators: `event_library` for Kafka publishing and `fastapi` for request-scoped context extraction.

With zero fan-in and zero fan-out within the codebase, this module sits as a leaf in the dependency graph—no other Integration Hub modules currently import it, though its public surface is shaped for consumption by orchestration and API layers. The isolation signals that higher-level modules have not yet wired these utilities into their request paths, or that they are invoked indirectly through dependency injection not visible to static analysis. The four files inside include `control_team_event_emitter.py`, which houses the emission logic, and `validation.py`, which handles header sanitization.

For the complete file inventory and line-level breakdowns, see the **Codebase Guide** entry for `src/reinvocation_ai_integration_hub/utils`.

_Domain hint: `Cross-cutting observability and request validation for an AI integration/orchestration platform`_

## Responsibility

Provides shared utility functions for the Integration Hub, primarily focused on observability and request hygiene. It emits Control Team lifecycle events (streams, journeys, steps, errors) to Kafka with trace/JWT context propagation via `contextvars`, and validates/sanitizes HTTP header identifiers (`trace_id`, `transaction_id`, `product_caller`) used across the service. The package is currently isolated in the dependency graph, indicating it is a leaf utility module ready to be consumed by higher-level API and orchestration layers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 24 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `emit_event`
- `emit_stream_started_event`
- `emit_stream_completed_event`
- `emit_journey_execution_started_event`
- `emit_journey_execution_completed_event`
- `emit_step_execution_started_event`
- `emit_step_execution_completed_event`
- `emit_step_execution_failed_event`
- `emit_step_execution_retry_event`
- `emit_http_error_event`
- `emit_internal_error_event`
- `emit_control_team_event`
- `build_event_context`
- `build_control_team_payload`
- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`
- `sanitize_trace_id`
- `sanitize_product_caller`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/utils/CT_Events_README.md` | This file documents the Control Team event bridge event schemas used by Integration Hub, includin… | — |
| `src/reinvention_ai_integration_hub/utils/__init__.py` | This is an empty initialization file for the utils package. It marks the utils directory as a Pyt… | — |
| `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py` | This file is responsible for emitting control team events to Kafka for monitoring and observabili… | `extract_trace_id`, `extract_bearer_token`, `set_event_jwt_token`, … (+15) |
| `src/reinvention_ai_integration_hub/utils/validation.py` | This file provides validation and sanitization utilities for HTTP headers and identifiers used in… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
