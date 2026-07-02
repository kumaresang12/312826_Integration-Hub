# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module serves as a self-contained Kafka publishing library with zero in-codebase collaborators—it is a pure leaf module exporting a single high-level entry point, `send_event`, alongside supporting primitives for context extraction and service lifecycle. Its responsibility is to emit CloudEvents-compliant, traceable messages enriched with tenant/user metadata derived from JWT tokens and OpenTelemetry spans, routing each event to a Kafka topic determined by event type and a configurable prefix. The public surface exposes `KafkaEventService`, `KafkaPublishService`, `EventContext`, `KafkaEvent`, `event_context_from_jwt`, and `Settings`, allowing consumers to either use the high-level `send_event` wrapper or compose their own event dispatch logic when finer control is required.

With fan-in and fan-out both zero, this module has no structural dependencies on sibling modules and no dependents within the analyzed codebase, positioning it as a reusable library artifact intended for import by services that need standardized event emission. The singleton `KafkaPublishService` manages producer lifecycle, while `config.py` loads Kafka bootstrap servers and topic prefixes from environment variables via Pydantic `Settings`, decoupling runtime configuration from code. The absence of degraded files and the clean four-file structure make this module straightforward to audit and onboard.

For a file-level inventory and purpose breakdown of `__init__.py`, `config.py`, `event_service.py`, and `publish_service.py`, see the **Codebase Guide** entry for `event-library/src/event_library`.

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a Kafka-based event publishing library that emits CloudEvents-compliant, contextually enriched events to Kafka topics. It exposes a high-level `send_event` helper that composes an `EventContext` (with tenant/user info from JWT and OpenTelemetry tracing metadata) with a payload, wraps them into a `KafkaEvent`, and dispatches through a singleton `KafkaPublishService` that manages producer lifecycle, topic derivation from event types, and asynchronous publishing. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. As an isolated module, it is intended to be imported by other services needing standardized event emission.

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
- `KafkaEventService`
- `EventContext`
- `KafkaEvent`
- `event_context_from_jwt`
- `KafkaPublishService`
- `Settings`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/src/event_library/__init__.py` | This file serves as the main package entry point for the event_library module. It provides a help… | `send_event`, `KafkaEventService` |
| `event-library/src/event_library/config.py` | Defines application configuration for Kafka using Pydantic settings. Loads Kafka bootstrap server… | `Settings` |
| `event-library/src/event_library/event_service.py` | Provides a KafkaEventService for emitting structured events to Kafka topics with contextual metad… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | This file provides a Kafka-based event publishing service that manages a singleton Kafka producer… | `KafkaPublishService` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
