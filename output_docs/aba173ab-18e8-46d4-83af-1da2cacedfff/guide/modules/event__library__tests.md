# Module — `event-library/tests`

_Domain hint: `event-driven messaging / observability testing`_

## Responsibility

Provides unit tests for the event-library's event publishing functionality, verifying `send_event` behavior including JWT enrichment, trace ID propagation, event context management, and validation of required event fields. This is an isolated test module with no inter-module dependencies in the project graph.

## Collaborators

- `event_library`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This file contains unit tests for the send_event functionality and related event context manageme… | — |

---

See also: [Modules index](index.md) — every module in this run.
