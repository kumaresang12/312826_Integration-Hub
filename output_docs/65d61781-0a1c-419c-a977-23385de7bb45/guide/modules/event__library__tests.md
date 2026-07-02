# Module — `event-library/tests`

_Domain hint: `Event-driven messaging / Kafka event publishing test harness`_

## Responsibility

Provides the pytest test suite for the event-library, exercising `send_event` and related event-context helpers to verify JWT-based sender enrichment, OpenTelemetry trace propagation, envelope validation, and Kafka header construction. It is an isolated test module with no fan-in or fan-out to other project modules.

## Collaborators

- `event_library`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This test file validates the behavior of the send_event function and related event context handli… | — |

---

See also: [Modules index](index.md) — every module in this run.
