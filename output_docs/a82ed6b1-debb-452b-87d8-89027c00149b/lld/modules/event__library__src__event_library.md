# Module — `event-library/src/event_library` (LLD)

The `event-library/src/event_library` module delivers a standalone event publishing library that wraps Kafka producer logic in a CloudEvents-compliant envelope, exposing seven public symbols including the high-level `send_event` helper and the core `KafkaEventService` class. Configuration lives in `Settings` (backed by `pydantic_settings`), which pulls Kafka bootstrap servers and topic prefix from the environment; the library composes `KafkaPublishService` for low-level producer management and `event_context_from_jwt` for extracting identity metadata from JWT tokens. With zero fan-in and zero fan-out within the analysed codebase, this module functions as a leaf library—no internal dependencies and no dependents—suggesting it is packaged for consumption by external services rather than invoked directly by sibling modules in the repository.

The public surface centres on `send_event`, which orchestrates payload validation (via `pydantic`), envelope construction (`KafkaEvent` dataclass), OpenTelemetry trace propagation, and asynchronous publishing to a topic derived from the event type name. The `EventContext` model captures requester identity and trace metadata, enriching every outbound message with correlation state that downstream consumers can use for distributed tracing and audit trails. Collaborator imports span `kafka` (aiokafka producer), `opentelemetry` (context injection), and `pydantic` (validation and settings), cementing the module's role as a side-effect surface for event egress.

For a line-by-line walkthrough of the four files inside this module—including `event_service.py` and `publish_service.py`—consult the **Codebase Guide** entry for `event-library/src/event_library`.

_Domain hint: `Event-driven messaging / Kafka event publishing infrastructure`_

## Responsibility

Provides a self-contained event publishing library that abstracts Kafka producer interactions behind a CloudEvents-compliant envelope. It offers a high-level `send_event` helper that validates payloads, constructs event envelopes (enriching them with JWT-derived context and OpenTelemetry trace propagation), and asynchronously publishes messages to Kafka topics derived from event type names. Configuration (bootstrap servers, topic prefix) is loaded via Pydantic settings from environment variables. The module is currently isolated in the dependency graph, indicating it is a standalone reusable library intended for consumption by external services.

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
| `event-library/src/event_library/__init__.py` | This file serves as the main entry point for the event-library package, providing a convenient he… | `send_event` |
| `event-library/src/event_library/config.py` | Defines configuration settings for the event library, specifically Kafka broker connection parame… | `Settings` |
| `event-library/src/event_library/event_service.py` | Provides a Kafka event publishing service that constructs CloudEvents-compliant event envelopes,… | `EventContext`, `KafkaEvent`, `KafkaEventService`, … (+1) |
| `event-library/src/event_library/publish_service.py` | Provides a Kafka-based event publishing service that handles connection management, topic routing… | `KafkaPublishService`, `_default_bootstrap_servers`, `_default_topic_prefix`, … (+2) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/event__library__src__event_library.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
