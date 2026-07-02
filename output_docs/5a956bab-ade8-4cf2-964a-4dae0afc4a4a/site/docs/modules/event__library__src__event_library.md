# Module — `event-library/src/event_library`

_Domain hint: `event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a Kafka-based event publishing library that offers a high-level `send_event` convenience API for emitting structured, traced, and enriched events to Kafka topics. It manages producer connections, derives topic names from event types, wraps events in standardized envelopes with OpenTelemetry tracing and JWT-derived context, and loads configuration (bootstrap servers, topic prefix) from environment variables. The module is currently isolated in the dependency graph, indicating it's a standalone reusable library intended to be consumed by external services.

## Public surface

- `send_event`
- `Settings`
- `EventContext`
- `KafkaEvent`
- `KafkaEventService`
- `event_context_from_jwt`
- `KafkaPublishService`

## Collaborators

- `kafka`
- `pydantic_settings`
- `opentelemetry`
- `pydantic`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event-library package, providing a simplified in… | `send_event` |
| `event-library/src/event_library/config.py` | Defines application configuration settings for Kafka connection using Pydantic BaseSettings, load… | `Settings` |
| `event-library/src/event_library/event_service.py` | Provides a Kafka-based event service that enriches, sanitizes, and publishes structured events wi… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that manages producer connections, topic routing,… | `KafkaPublishService`, `_default_bootstrap_servers`, `_default_topic_prefix`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
