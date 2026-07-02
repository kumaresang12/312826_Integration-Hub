# Module — `event-library/src/event_library`

_Domain hint: `Event-driven messaging infrastructure / Kafka event publishing`_

## Responsibility

Provides a self-contained event publishing library that emits CloudEvents-compatible messages to Kafka. It wraps producer lifecycle management, topic derivation from event types, and enriches event envelopes with contextual metadata extracted from JWT tokens and OpenTelemetry traces. The top-level `send_event` function offers a simplified public API, composing `KafkaEventService` (envelope construction and context handling) over `KafkaPublishService` (connection and delivery), with configuration loaded via Pydantic `Settings` from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone utility intended to be consumed by external services.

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
| `event-library/src/event_library/__init__.py` | This is the main entry point for the event_library package. It exposes a public API for sending e… | `send_event` |
| `event-library/src/event_library/config.py` | Defines application configuration settings for Kafka integration, including bootstrap servers and… | `Settings` |
| `event-library/src/event_library/event_service.py` | This file provides a Kafka event publishing service that builds CloudEvents-compatible message en… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | This file provides a Kafka-based event publishing service that handles connection management, top… | `KafkaPublishService`, `_topic_from_event_type`, `_sub_topic_from_event_type`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
