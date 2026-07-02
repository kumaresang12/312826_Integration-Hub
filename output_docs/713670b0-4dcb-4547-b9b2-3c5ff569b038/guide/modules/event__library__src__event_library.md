# Module — `event-library/src/event_library`

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a self-contained Kafka event publishing library that offers a high-level API (`send_event`) for emitting CloudEvents-compatible structured events. It manages Kafka connections, serializes payloads, routes events to topics derived from event type, and enriches messages with OpenTelemetry trace context and JWT-derived event context. Configuration is driven by environment variables via `Settings`. As an isolated module (no fan-in/fan-out in the graph block), it acts as a standalone reusable utility intended to be consumed by external services needing event emission.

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

See also: [Modules index](index.md) — every module in this run.
