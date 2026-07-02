# Module — `spikes/HUB-004/consumer`

_Domain hint: `Event-driven messaging / Kafka consumer for a Control Tower manifest event pipeline (spike prototype)`_

## Responsibility

Provides a Kafka-based Control Tower consumer for the HUB-004 spike that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), functioning as a standalone spike artifact.

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This is an initialization file for the consumer package that imports the ControlTowerConsumer cla… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer specifically for Control Tower that subscribes to manifest… | `ControlTowerConsumer`, `main` |

---

See also: [Modules index](index.md) — every module in this run.
