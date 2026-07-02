# Module — `src/reinvention_ai_integration_hub/utils`

_Domain hint: `Cross-cutting infrastructure utilities for AI integration hub — event telemetry/observability and request tracing`_

## Responsibility

Provides shared utility functionality for the Integration Hub, including a comprehensive Control Team event emission subsystem (lifecycle events for streams, journeys, and step executions with JWT/trace context tracking and Kafka publication) and validation/sanitization helpers for API tracing headers. Also documents the Control Team event schemas via `CT_Events_README.md`. Currently isolated in the dependency graph with no recorded intra-project fan-in or fan-out.

## Public surface

- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
- `emit_http_error_event`
- `emit_internal_error_event`
- `build_event_context`
- `emit_event`
- `emit_stream_started_event`
- `emit_stream_completed_event`
- `emit_journey_execution_started_event`
- `emit_journey_execution_completed_event`
- `emit_step_execution_started_event`
- `emit_step_execution_completed_event`
- `emit_step_execution_failed_event`
- `emit_step_execution_retry_event`
- `build_control_team_payload`
- `emit_control_team_event`
- `validate_trace_id`
- `validate_transaction_id`
- `validate_product_caller`
- `validated_optional_headers`
- `sanitize_trace_id`
- `sanitize_product_caller`

## Collaborators

- `event_library`
- `fastapi`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/utils/CT_Events_README.md` | Documentation file that describes the Control Team (CT) event schemas and formats emitted by the… | — |
| `src/reinvention_ai_integration_hub/utils/__init__.py` | This is an empty utility package initializer that serves as a namespace marker for the utils subp… | — |
| `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py` | This file implements a comprehensive event emitter for Control Team events, handling extraction,… | `extract_trace_id`, `extract_bearer_token`, `set_event_jwt_token`, … (+15) |
| `src/reinvention_ai_integration_hub/utils/validation.py` | Provides validation and sanitization functions for API tracing headers (trace_id, transaction_id,… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
