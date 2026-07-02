# Module — `spikes/HUB-004/consumer`

_Domain hint: `Event-driven messaging / Control Tower manifest event consumption (Kafka + Avro)`_

## Responsibility

Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via a Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module is isolated in the dependency graph (no internal fan-in/fan-out) and appears to be a standalone spike prototype under HUB-004.

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module. It imports the ControlTowerC… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for Control Tower that subscribes to manifest events, deser… | `ControlTowerConsumer`, `main` |

---

See also: [Modules index](index.md) — every module in this run.
