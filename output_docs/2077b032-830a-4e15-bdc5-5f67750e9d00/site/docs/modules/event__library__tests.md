# Module — `event-library/tests`

_Domain hint: `Event-driven messaging / observability testing`_

## Responsibility

Provides the unit test suite for the `event_library` module, exercising the `send_event` functionality end-to-end. Tests cover event emission, envelope schema validation, JWT-based context enrichment, OpenTelemetry trace propagation, and `EventContext` sanitization. The module is isolated in the dependency graph (no fan-in or fan-out to other internal modules), consistent with a test-only package that imports `event_library` as its subject under test.

## Public surface

- `_SpanContext`
- `_Span`

## Collaborators

- `event_library`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This file contains unit tests for the event_library's send_event functionality, verifying event e… | `_SpanContext`, `_Span` |

---

See also: [Modules index](index.md) — every module in this run.
