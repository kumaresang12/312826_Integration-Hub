# Module — `spikes/HUB-004/consumer`

_Domain hint: `Event-driven messaging / Kafka consumer for a Control Tower manifest-event system`_

## Responsibility

Provides a Kafka consumer package for Control Tower that subscribes to manifest event topics, deserializes Avro-encoded messages via Schema Registry, validates correlation IDs, and dispatches events to pluggable handlers. Manages consumer lifecycle including graceful shutdown through signal handling. This module is isolated (no intra-project imports or importers in the graph), suggesting it is a standalone spike/prototype under HUB-004.

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module, making it a Python package.… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | Implements a Kafka consumer for Control Tower that subscribes to manifest events, deserializes Av… | `ControlTowerConsumer`, `main` |

---

See also: [Modules index](index.md) — every module in this run.
