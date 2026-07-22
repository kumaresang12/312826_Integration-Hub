# Module — `event-library/src/event_library`

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a Kafka-based event publishing library that emits structured, CloudEvents-compliant events enriched with tenant/user context extracted from JWTs and OpenTelemetry tracing metadata. It manages a singleton Kafka producer, derives topics from event types using configured prefixes, and exposes a simple `send_event` helper for callers to publish validated event context and payloads. This module is currently isolated in the dependency graph (no known internal consumers or providers).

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
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that manages a singleton producer, publishes even… | `KafkaPublishService`, `_topic_from_event_type`, `_sub_topic_from_event_type`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
