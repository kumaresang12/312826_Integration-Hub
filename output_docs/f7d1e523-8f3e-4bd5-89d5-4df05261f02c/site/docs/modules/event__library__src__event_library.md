# Module — `event-library/src/event_library`

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a Kafka-based event publishing library that emits CloudEvents-compliant, contextually enriched events to Kafka topics. It exposes a high-level `send_event` helper that composes an `EventContext` (with tenant/user info from JWT and OpenTelemetry tracing metadata) with a payload, wraps them into a `KafkaEvent`, and dispatches through a singleton `KafkaPublishService` that manages producer lifecycle, topic derivation from event types, and asynchronous publishing. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. As an isolated module, it is intended to be imported by other services needing standardized event emission.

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

See also: [Modules index](index.md) — every module in this run.
