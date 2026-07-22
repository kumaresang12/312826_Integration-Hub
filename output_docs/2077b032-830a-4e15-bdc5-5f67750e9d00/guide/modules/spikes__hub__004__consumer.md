# Module — `spikes/HUB-004/consumer`

_Domain hint: `Event-driven orchestration / Control Tower manifest event consumption (Kafka + Avro messaging)`_

## Responsibility

Provides a standalone Kafka consumer for the Control Tower spike (HUB-004) that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches journey and step events from compiled manifests through configurable handlers. This module is isolated in the dependency graph (no internal fan-in or fan-out), indicating it operates as a self-contained spike/prototype for consuming manifest events.

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module, establishing the consumer pa… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for the Control Tower that subscribes to manifest events, d… | `ControlTowerConsumer`, `main` |

---

See also: [Modules index](index.md) — every module in this run.
