# Module — `event-library/tests`

_Domain hint: `Event publishing / observability testing`_

## Responsibility

Provides the test suite for the `event_library` module, verifying `send_event` behavior, `EventContext` initialization, JWT-based field enrichment, OpenTelemetry trace propagation, Pydantic validation error handling, and context sanitization. Runs in isolation with no intra-project dependencies according to the graph.

## Collaborators

- `event_library`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This test file verifies the behavior of the event_library's send_event function and related utili… | — |

---

See also: [Modules index](index.md) — every module in this run.
