# Module — `src/reinvention_ai_integration_hub/utils` (LLD)

The `src/reinvention_ai_integration_hub/utils` module serves as the observability and request-identity spine for the Integration Hub, concentrating two critical concerns: emitting Control Team lifecycle events to AWS EventBridge/Kafka via `event_library`, and extracting or validating trace/session/JWT tokens from FastAPI request headers. Its public surface exports twelve functions—`emit_journey_execution_started_event`, `emit_step_execution_completed_event`, `extract_trace_id`, `set_event_jwt_token`, and siblings—that together manage context propagation across async boundaries using Python's `contextvars` and dispatch structured events for stream, journey, and step execution milestones. The module depends on `event_library` for the event bridge client and `fastapi` for header extraction, but the substrate reports zero fan-in and zero fan-out, indicating that no other captured modules import this utility layer in the analyzed dependency graph; this suggests it is either consumed by route handlers not modeled as distinct modules or serves as a standalone helper bundle.

Four files comprise the implementation: `control_team_event_emitter.py` houses the event emission logic, `validation.py` provides header sanitization, `CT_Events_README.md` documents the event schemas, and `__init__.py` marks the package. The module's isolation in the dependency graph—no dependent modules recorded—may reflect limited static-analysis visibility into route-level imports or a recent refactoring that has not yet wired these utilities into the broader codebase. For the complete file manifest and per-file purposes, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/utils`.

_Domain hint: `Observability and request-tracing utilities for an AI integration hub`_

## Responsibility

Provides shared utility infrastructure for the Integration Hub, primarily focused on observability and request identity concerns. Emits Control Team lifecycle events (stream, journey, step execution, errors) to AWS EventBridge/Kafka via `event_library`, managing trace/session/JWT context propagation across async boundaries using `contextvars`. Also supplies header validation and sanitization helpers for trace IDs, transaction IDs, and product caller identifiers used across FastAPI routes. This module is isolated in the dependency graph (no fan-in/fan-out captured), suggesting it is either a leaf utility layer imported implicitly or standalone helpers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 24 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/utils/CT_Events_README.md` | Documents the Control Team event bridge schemas and event types used by the Integration Hub for e… | — |
| `src/reinvention_ai_integration_hub/utils/__init__.py` | This is an empty initialization file that marks the 'utils' directory as a Python package, allowi… | — |
| `src/reinvention_ai_integration_hub/utils/control_team_event_emitter.py` | This file is responsible for emitting control team events to Kafka for observability and monitori… | `_normalize_trace_id`, `_resolve_trace_id`, `_ct_events_enabled`, … (+18) |
| `src/reinvention_ai_integration_hub/utils/validation.py` | Provides validation and sanitization utilities for HTTP headers related to tracing and product id… | `validate_trace_id`, `validate_transaction_id`, `validate_product_caller`, … (+3) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__utils.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
