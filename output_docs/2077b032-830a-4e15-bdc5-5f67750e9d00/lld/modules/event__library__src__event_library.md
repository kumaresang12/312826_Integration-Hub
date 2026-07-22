# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module provides a Kafka-based event publishing library that emits CloudEvents-compliant messages enriched with tenant and user context extracted from JWTs, plus OpenTelemetry tracing metadata. It exposes a minimal public surface—`send_event`, `KafkaEventService`, `EventContext`, `KafkaEvent`, `event_context_from_jwt`, `KafkaPublishService`, and `Settings`—sufficient for callers to publish validated events without managing producer lifecycle or topic derivation logic. The module manages a singleton Kafka producer internally and derives topic names from event types using configured prefixes, encapsulating the connection details and serialization behind a simple functional interface.

Notably, this module has zero fan-in and zero fan-out within the analyzed codebase: no internal modules depend on it, and it depends on no other application modules. This isolation suggests either that it is consumed only by external services, that it was recently introduced and not yet integrated, or that the dependency graph extraction did not capture runtime consumers. The lack of collaborators means there are no layering constraints to validate here, but it also implies the module's actual usage patterns are invisible to static analysis.

For a complete file-level breakdown of the four implementation files—including `config.py`, `event_service.py`, and `publish_service.py`—consult the Codebase Guide entry for `event-library/src/event_library`, which lists each file's purpose and helps locate the singleton producer initialization and JWT context extraction logic.

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a Kafka-based event publishing library that emits structured, CloudEvents-compliant events enriched with tenant/user context extracted from JWTs and OpenTelemetry tracing metadata. It manages a singleton Kafka producer, derives topics from event types using configured prefixes, and exposes a simple `send_event` helper for callers to publish validated event context and payloads. This module is currently isolated in the dependency graph (no known internal consumers or providers).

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
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that manages a singleton producer, publishes even… | `KafkaPublishService`, `_topic_from_event_type`, `_sub_topic_from_event_type`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
