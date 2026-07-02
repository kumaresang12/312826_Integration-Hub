# Module — `event-library/src/event_library`

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a self-contained event publishing library that abstracts Kafka producer interactions behind a CloudEvents-compliant envelope. It offers a high-level `send_event` helper that validates payloads, constructs event envelopes (enriching them with JWT-derived context and OpenTelemetry trace propagation), and asynchronously publishes messages to Kafka topics derived from event type names. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone reusable library intended for consumption by external services.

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
- `opentelemetry`
- `pydantic_settings`
- `pydantic`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event-library package, providing a convenient he… | `send_event` |
| `event-library/src/event_library/config.py` | Defines configuration settings for the event library, specifically Kafka broker connection parame… | `Settings` |
| `event-library/src/event_library/event_service.py` | Provides a Kafka event publishing service that constructs CloudEvents-compliant event envelopes,… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that handles connection management, topic routing… | `KafkaPublishService`, `_default_bootstrap_servers`, `_default_topic_prefix`, … (+2) |

---

See also: [Modules index](index.md) — every module in this run.
