# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module presents zero fan-in and zero fan-out within the repository, signaling its role as a standalone library intended for consumption by external services rather than sibling modules. Its public surface exports seven symbols—`send_event`, `Settings`, `EventContext`, `KafkaEvent`, `KafkaEventService`, `event_context_from_jwt`, and `KafkaPublishService`—that together form a layered Kafka publishing façade: `send_event` composes `KafkaEventService` (CloudEvents-compatible event enrichment, JWT claim extraction, OpenTelemetry trace propagation) over `KafkaPublishService` (producer lifecycle, topic resolution, header encoding). Configuration is driven by the pydantic `Settings` class, which manages bootstrap servers and topic prefix at the module boundary.

The isolation in the dependency graph is deliberate rather than indicative of neglect; the module's four files collectively provide a self-contained event publishing contract that downstream services will import directly. This leaf-module posture keeps the event library decoupled from any in-repo service logic, avoiding bidirectional dependencies that would complicate versioning or extraction. The absence of collaborators or dependents means that architectural changes—such as swapping the underlying Kafka client or altering the CloudEvents schema—remain confined to these four files, provided the public surface remains stable.

For the file-level breakdown of `config.py`, `event_service.py`, `publish_service.py`, and `__init__.py`, consult the **Codebase Guide** entry for `event-library/src/event_library`, which enumerates each file's purpose and the classes it exports.

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

This module provides a self-contained Kafka event publishing library that emits structured, CloudEvents-compatible events enriched with JWT claim context and OpenTelemetry trace propagation. It exposes a top-level `send_event` facade that composes `KafkaEventService` (event enrichment and formatting) over `KafkaPublishService` (Kafka producer management, topic resolution, and header encoding), with configuration driven by pydantic `Settings` for bootstrap servers and topic prefix. The module is currently isolated in the dependency graph, indicating it is intended to be consumed as a standalone library by external services rather than by other in-repo modules.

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
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event_library package, providing a convenient he… | `send_event` |
| `event-library/src/event_library/config.py` | Defines application configuration settings for Kafka integration using Pydantic settings. Provide… | `Settings` |
| `event-library/src/event_library/event_service.py` | This file provides a service for publishing structured events to Kafka with automatic enrichment… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | This file provides a Kafka-based event publishing service that manages producer connections and p… | `KafkaPublishService`, `_topic_from_event_type`, `_sub_topic_from_event_type`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
