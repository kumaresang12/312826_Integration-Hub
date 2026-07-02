# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module provides a self-contained event publishing library that emits CloudEvents-compatible messages to Kafka, wrapping producer lifecycle management, topic derivation from event types, and contextual metadata enrichment from JWT tokens and OpenTelemetry traces. Its public surface exposes seven symbols—most notably `send_event`, `KafkaEventService`, and `KafkaPublishService`—that together compose a layered publishing stack: the top-level `send_event` function delegates envelope construction and context handling to `KafkaEventService`, which in turn delegates connection management and delivery to `KafkaPublishService`. Configuration is loaded via Pydantic `Settings` from environment variables, declared in `config.py`.

The module currently sits isolated in the dependency graph with zero fan-in and zero fan-out, meaning no other modules in the codebase depend on it and it depends on no other local modules. This isolation is consistent with its design as a standalone utility library intended for consumption by external services, though it also signals that no integration points exist within the current system—downstream consumers must explicitly import and invoke `send_event` or instantiate the services directly. The four files in the module are not degraded, and the public surface is cleanly bounded, suggesting stable internal boundaries.

For a breakdown of the individual files (`__init__.py`, `config.py`, `event_service.py`, `publish_service.py`) and their detailed purposes, see the Codebase Guide entry for `event-library/src/event_library`.

_Domain hint: `Event-driven messaging infrastructure / Kafka event publishing`_

## Responsibility

Provides a self-contained event publishing library that emits CloudEvents-compatible messages to Kafka. It wraps producer lifecycle management, topic derivation from event types, and enriches event envelopes with contextual metadata extracted from JWT tokens and OpenTelemetry traces. The top-level `send_event` function offers a simplified public API, composing `KafkaEventService` (envelope construction and context handling) over `KafkaPublishService` (connection and delivery), with configuration loaded via Pydantic `Settings` from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone utility intended to be consumed by external services.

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
| `event-library/src/event_library/__init__.py` | This is the main entry point for the event_library package. It exposes a public API for sending e… | `send_event` |
| `event-library/src/event_library/config.py` | Defines application configuration settings for Kafka integration, including bootstrap servers and… | `Settings` |
| `event-library/src/event_library/event_service.py` | This file provides a Kafka event publishing service that builds CloudEvents-compatible message en… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | This file provides a Kafka-based event publishing service that handles connection management, top… | `KafkaPublishService`, `_topic_from_event_type`, `_sub_topic_from_event_type`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
