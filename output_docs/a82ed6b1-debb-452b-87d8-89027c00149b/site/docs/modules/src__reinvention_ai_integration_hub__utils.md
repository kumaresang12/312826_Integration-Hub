# Module — `src/reinvention_ai_integration_hub/utils`

_Domain hint: `Observability and tracing utilities for an AI integration/orchestration platform`_

## Responsibility

Provides cross-cutting utility helpers for the Integration Hub, primarily (1) a Kafka-backed control team event emitter that captures tracing context (trace IDs, JWT bearer tokens, session identifiers) from HTTP requests or event payloads and publishes structured lifecycle events for journeys, streams, and step executions, and (2) HTTP header validation/sanitization for tracing fields like `trace_id`, `transaction_id`, and `product_caller`. Also includes documentation (`CT_Events_README.md`) describing the event bridge schemas. The graph reports this module as isolated, indicating it is likely imported dynamically or intended as a shared utility layer not yet reflected in static import edges.

## Public surface

- `extract_trace_id`
- `extract_bearer_token`
- `set_event_jwt_token`
- `remember_event_jwt_context`
- `build_event_context`
- `emit_event`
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
| `src/reinvention_ai_integration_hub/utils/CT_Events_README.md` | Documents the Control Team event bridge schemas and JSON structures used by Integration Hub for e… | — |
| `src/reinvention_ai_integration_hub/utils/__init__.py` | This file serves as an initialization module for the utils package, making it importable as a Pyt… | — |
| `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py` | This file provides a comprehensive event emission system for control team events, handling extrac… | `extract_trace_id`, `extract_bearer_token`, `set_event_jwt_token`, … (+15) |
| `src/reinvention_ai_integration_hub/utils/validation.py` | This file provides validation utilities for HTTP tracing headers (trace_id, transaction_id, produ… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+3) |

---

See also: [Modules index](index.md) — every module in this run.
