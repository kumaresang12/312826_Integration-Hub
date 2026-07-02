# Module — `event-library/tests`

_Domain hint: `Event publishing / messaging infrastructure testing`_

## Responsibility

Provides the unit test suite for the `event-library` package, validating event publishing behavior via `send_event`, including JWT-based context enrichment, required-field validation, OpenTelemetry trace propagation, and outbound header construction. This module is isolated in the dependency graph (no fan-in/fan-out) as it is a test-only consumer of `event_library`.

## Collaborators

- `event_library`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This file contains unit tests for the event-library's send_event functionality, testing event pub… | — |

---

See also: [Modules index](index.md) — every module in this run.
