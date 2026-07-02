# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module supplies a self-contained Kafka publishing library with zero fan-in and zero fan-out within this codebase, positioning it as a leaf module designed for external consumption rather than internal orchestration. Its public surface exports a high-level `send_event` function alongside foundational types (`KafkaEvent`, `EventContext`, `Settings`) and two service abstractions (`KafkaEventService`, `KafkaPublishService`), plus a JWT extraction helper (`event_context_from_jwt`). The module encapsulates topic routing logic (deriving Kafka topics from event type), CloudEvents envelope serialization, and OpenTelemetry trace propagation, presenting a batteries-included facade for event emission that requires only environment-driven configuration via `Settings`.

Because this module shows no collaborators or dependency edges in the graph, it operates in deliberate isolation—either it has not yet been wired into the surrounding system or it exists as a portable artifact intended for import by services outside this monorepo. The absence of dependents means no other module currently calls `send_event` or instantiates `KafkaEventService`, which flags this as either dormant infrastructure or a candidate for extraction into a standalone package. Reviewers should verify whether the isolation is intentional (clean boundary for a shared library) or accidental (incomplete integration), as the module's readiness depends on that distinction.

For the complete file inventory and per-file responsibilities within `event-library/src/event_library`, consult the **Codebase Guide** entry for this module, which enumerates all four constituent files including `__init__.py`, `config.py`, `event_service.py`, and `publish_service.py`.

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a self-contained Kafka event publishing library that offers a high-level API (`send_event`) for emitting CloudEvents-compatible structured events. It manages Kafka connections, serializes payloads, routes events to topics derived from event type, and enriches messages with OpenTelemetry trace context and JWT-derived event context. Configuration is driven by environment variables via `Settings`. As an isolated module (no fan-in/fan-out in the graph block), it acts as a standalone reusable utility intended to be consumed by external services needing event emission.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 7 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `send_event`
- `Settings`
- `EventContext`
- `KafkaEvent`
- `KafkaEventService`
- `event_context_from_jwt`
- `KafkaPublishService`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event_library package, providing a simplified pu… | `send_event` |
| `event-library/src/event_library/config.py` | Defines configuration settings for the event library, specifically Kafka connection parameters (b… | `Settings` |
| `event-library/src/event_library/event_service.py` | This file provides a Kafka-based event service for publishing structured events with CloudEvents-… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that handles asynchronous publishing of events to… | `KafkaPublishService`, `_default_bootstrap_servers`, `_default_topic_prefix`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
