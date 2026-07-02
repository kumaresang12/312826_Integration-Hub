# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module serves as a standalone Kafka-based event publishing library, exposing a clean public surface of seven symbols anchored by the `send_event` convenience function and the `KafkaEventService` and `KafkaPublishService` classes. With zero fan-in and zero fan-out within the analyzed codebase, this module occupies an isolated position in the dependency graph—it neither depends on nor is depended upon by any other internal modules, confirming its design as a reusable library intended for consumption by external services rather than tight integration with sibling components. Its only collaborators are external infrastructure and utility packages: `kafka` for broker connectivity, `pydantic` and `pydantic_settings` for configuration schema (`Settings` loads bootstrap servers and topic prefix from environment variables), and `opentelemetry` for distributed tracing injection into event envelopes.

The module's responsibility centers on wrapping application events in standardized `KafkaEvent` envelopes that carry OpenTelemetry trace context and optional JWT-derived metadata (via `event_context_from_jwt` and the `EventContext` model), then routing them to Kafka topics derived from event type names. The high-level `send_event` API abstracts producer lifecycle and topic resolution, while `KafkaPublishService` handles lower-level connection pooling and publish semantics. This layering allows consuming services to emit structured, traced events with minimal boilerplate while preserving flexibility for advanced use cases that instantiate `KafkaEventService` directly.

For a detailed breakdown of the four implementing files—including `__init__.py`, `config.py`, `event_service.py`, and `publish_service.py`—consult the Codebase Guide entry for `event-library/src/event_library`, which enumerates each file's purpose and role in the module's internal composition.

_Domain hint: `event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a Kafka-based event publishing library that offers a high-level `send_event` convenience API for emitting structured, traced, and enriched events to Kafka topics. It manages producer connections, derives topic names from event types, wraps events in standardized envelopes with OpenTelemetry tracing and JWT-derived context, and loads configuration (bootstrap servers, topic prefix) from environment variables. The module is currently isolated in the dependency graph, indicating it's a standalone reusable library intended to be consumed by external services.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 7 symbol(s) |
| Collaborators | 4 |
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
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event-library package, providing a simplified in… | `send_event` |
| `event-library/src/event_library/config.py` | Defines application configuration settings for Kafka connection using Pydantic BaseSettings, load… | `Settings` |
| `event-library/src/event_library/event_service.py` | Provides a Kafka-based event service that enriches, sanitizes, and publishes structured events wi… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that manages producer connections, topic routing,… | `KafkaPublishService`, `_default_bootstrap_servers`, `_default_topic_prefix`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
