# Module — `event-library/tests`

_Domain hint: `Event publishing / observability testing`_

## Responsibility

Provides the unit test suite for the `event-library` module, verifying the behavior of `send_event` and `EventContext` including event emission, JWT token enrichment, trace ID propagation, OpenTelemetry integration, and validation of required fields. It is an isolated test module with no fan-in or fan-out to other project modules.

## Collaborators

- `event_library`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This file contains unit tests for the send_event functionality and EventContext behavior in the e… | — |

---

See also: [Modules index](index.md) — every module in this run.
