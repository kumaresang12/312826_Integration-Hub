# Module — `src/reinvention_ai_integration_hub/utils`

_Domain hint: `Observability and request-tracing utilities for an AI integration hub`_

## Responsibility

Provides shared utility infrastructure for the Integration Hub, primarily focused on observability and request identity concerns. Emits Control Team lifecycle events (stream, journey, step execution, errors) to AWS EventBridge/Kafka via `event_library`, managing trace/session/JWT context propagation across async boundaries using `contextvars`. Also supplies header validation and sanitization helpers for trace IDs, transaction IDs, and product caller identifiers used across FastAPI routes. This module is isolated in the dependency graph (no fan-in/fan-out captured), suggesting it is either a leaf utility layer imported implicitly or standalone helpers.

## Public surface

- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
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
- `emit_http_error_event`
- `emit_internal_error_event`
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
| `src/reinvention_ai_integration_hub/utils/CT_Events_README.md` | Documents the Control Team event bridge schemas and event types used by the Integration Hub for e… | — |
| `src/reinvention_ai_integration_hub/utils/__init__.py` | This is an empty initialization file that marks the 'utils' directory as a Python package, allowi… | — |
| `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py` | This file is responsible for emitting control team events to Kafka for observability and monitori… | `_normalize_trace_id`, `_resolve_trace_id`, `_ct_events_enabled`, … (+18) |
| `src/reinvention_ai_integration_hub/utils/validation.py` | Provides validation and sanitization utilities for HTTP headers related to tracing and product id… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
