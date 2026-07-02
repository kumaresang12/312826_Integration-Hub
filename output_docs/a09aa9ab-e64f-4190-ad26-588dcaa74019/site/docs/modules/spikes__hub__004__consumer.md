# Module — `spikes/HUB-004/consumer`

_Domain hint: `Event-driven messaging / Control Tower observability for manifest processing`_

## Responsibility

Provides a Kafka-based Control Tower consumer that subscribes to the `skyhigh.manifest.events.v1` topic, deserializes Avro-encoded manifest journey and step events via the schema registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is an isolated spike (HUB-004) with no in-repo consumers or dependencies in the module graph.

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module, making it a Python package.… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for the Control Tower that subscribes to manifest events (s… | `ControlTowerConsumer`, `main` |

---

See also: [Modules index](index.md) — every module in this run.
