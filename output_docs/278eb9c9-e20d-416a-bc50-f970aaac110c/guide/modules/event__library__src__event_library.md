# Module — `event-library/src/event_library`

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

This module provides a self-contained Kafka event publishing library that emits structured, CloudEvents-compatible events enriched with JWT claim context and OpenTelemetry trace propagation. It exposes a top-level `send_event` facade that composes `KafkaEventService` (event enrichment and formatting) over `KafkaPublishService` (Kafka producer management, topic resolution, and header encoding), with configuration driven by pydantic `Settings` for bootstrap servers and topic prefix. The module is currently isolated in the dependency graph, indicating it is intended to be consumed as a standalone library by external services rather than by other in-repo modules.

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
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event_library package, providing a convenient he… | `send_event` |
| `event-library/src/event_library/config.py` | Defines application configuration settings for Kafka integration using Pydantic settings. Provide… | `Settings` |
| `event-library/src/event_library/event_service.py` | This file provides a service for publishing structured events to Kafka with automatic enrichment… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | This file provides a Kafka-based event publishing service that manages producer connections and p… | `KafkaPublishService`, `_topic_from_event_type`, `_sub_topic_from_event_type`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
