# Module — `event-library/tests` (LLD)

The `event-library/tests` directory holds the canonical unit test suite for the `event_library` module, exercising end-to-end event emission flows including envelope schema validation, JWT-based context enrichment, OpenTelemetry trace propagation, and `EventContext` sanitization. With zero fan-in and zero fan-out to other internal modules, this is a pure leaf test package—it imports the subject under test but contributes nothing to production builds. The public surface exports `_SpanContext` and `_Span`, which are test fixtures or stubs enabling controlled tracing scenarios in the test harness rather than public API contracts intended for broader consumption.

The single file `test_send_event.py` anchors all coverage, targeting the `send_event` function and verifying that emitted events carry correct envelope metadata and propagate distributed trace context. This test suite's isolated position in the dependency graph confirms that no production module depends on it, avoiding the layering violation of production code calling test utilities. Engineers modifying `event_library` should treat this suite as the primary regression safety net and ensure new event schema variants or context enrichment logic receive corresponding test cases here.

For a complete file-by-file breakdown of this module's structure, consult the **Codebase Guide** entry for `event-library/tests`.

_Domain hint: `Event-driven messaging / observability testing`_

## Responsibility

Provides the unit test suite for the `event_library` module, exercising the `send_event` functionality end-to-end. Tests cover event emission, envelope schema validation, JWT-based context enrichment, OpenTelemetry trace propagation, and `EventContext` sanitization. The module is isolated in the dependency graph (no fan-in or fan-out to other internal modules), consistent with a test-only package that imports `event_library` as its subject under test.

## At a glance

| Dimension | Value |
|---|---|
| Files | 1 |
| Public surface | 2 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `_SpanContext`
- `_Span`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/tests/test_send_event.py` | This file contains unit tests for the event_library's send_event functionality, verifying event e… | `_SpanContext`, `_Span` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__tests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
