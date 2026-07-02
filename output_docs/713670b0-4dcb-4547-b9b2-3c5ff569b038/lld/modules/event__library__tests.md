# Module — `event-library/tests` (LLD)

The `event-library/tests` directory houses the test suite for the `event_library` module, exercising `send_event` behavior, `EventContext` initialization, JWT-based field enrichment, OpenTelemetry trace propagation, Pydantic validation error handling, and context sanitization. With fan-in and fan-out both at zero, this is a leaf module in the dependency graph—it runs in isolation and no other module depends on it. The sole collaborator is `event_library` itself, which the tests import to verify correctness.

Notably, the module exposes no public surface; `test_send_event.py` defines test functions consumed only by the test runner, not by production code. This keeps the test boundary clean and prevents accidental coupling from application logic importing test fixtures. The single-file structure signals that the event library's contract surface is narrow enough to validate in one test suite, though growth may eventually warrant splitting by concern (context handling, validation, telemetry).

For the full file manifest and per-file purpose statements within this module, see the **Codebase Guide** entry for `event-library/tests`.

_Domain hint: `Event publishing / observability testing`_

## Responsibility

Provides the test suite for the `event_library` module, verifying `send_event` behavior, `EventContext` initialization, JWT-based field enrichment, OpenTelemetry trace propagation, Pydantic validation error handling, and context sanitization. Runs in isolation with no intra-project dependencies according to the graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 0 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This test file verifies the behavior of the event_library's send_event function and related utili… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
