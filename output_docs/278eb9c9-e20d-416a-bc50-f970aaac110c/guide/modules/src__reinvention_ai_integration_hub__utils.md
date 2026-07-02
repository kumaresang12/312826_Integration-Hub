# Module — `src/reinvention_ai_integration_hub/utils`

_Domain hint: `AI integration hub observability and request validation — Control Team lifecycle event telemetry and API header hygiene`_

## Responsibility

Provides shared utility functionality for the reinvention_ai_integration_hub package, including a comprehensive Control Team event emission system that publishes lifecycle events (stream, journey, step) to Kafka with proper context propagation (JWT tokens, trace IDs, session IDs), and HTTP header validation/sanitization helpers for FastAPI endpoints (trace IDs, transaction IDs, product callers). Also includes reference documentation (CT_Events_README.md) describing the Control Team event schemas.

## Public surface

- `emit_event`
- `emit_control_team_event`
- `build_control_team_payload`
- `build_event_context`
- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
- `emit_http_error_event`
- `emit_internal_error_event`
- `emit_stream_started_event`
- `emit_stream_completed_event`
- `emit_journey_execution_started_event`
- `emit_journey_execution_completed_event`
- `emit_step_execution_started_event`
- `emit_step_execution_completed_event`
- `emit_step_execution_failed_event`
- `emit_step_execution_retry_event`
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
| `src/reinvention_ai_integration_hub/utils/CT_Events_README.md` | Documentation file describing Control Team event schemas and JSON structures for events emitted b… | — |
| `src/reinvention_ai_integration_hub/utils/__init__.py` | This is an empty __init__.py file that marks the utils directory as a Python package, allowing it… | — |
| `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py` | This file provides a comprehensive event emission system for control team events, handling extrac… | `extract_trace_id`, `extract_bearer_token`, `set_event_jwt_token`, … (+15) |
| `src/reinvention_ai_integration_hub/utils/validation.py` | Provides validation and sanitization utilities for HTTP headers, specifically for trace IDs (UUID… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
