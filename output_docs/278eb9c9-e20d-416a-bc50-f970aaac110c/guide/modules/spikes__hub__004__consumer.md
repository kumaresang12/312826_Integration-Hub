# Module — `spikes/HUB-004/consumer`

_Domain hint: `Control Tower event streaming / Kafka-based manifest event consumption`_

## Responsibility

Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module appears isolated in the dependency graph (no fan-in or fan-out to other project modules), suggesting it's a standalone spike/prototype under HUB-004.

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This is a package initialization file for the consumer module. It imports the ControlTowerConsume… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for Control Tower that subscribes to manifest events, deser… | `ControlTowerConsumer`, `main` |

---

See also: [Modules index](index.md) — every module in this run.
