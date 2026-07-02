# Module — `spikes/HUB-004/consumer` (LLD)

The `spikes/HUB-004/consumer` module implements a Kafka-based Control Tower consumer for observability of manifest processing events, subscribing to the `skyhigh.manifest.events.v1` topic and deserializing Avro-encoded journey and step events via schema registry. Its public surface exports `ControlTowerConsumer` and a `main` entry point, offering a standalone spike with zero fan-in and zero fan-out—no other module in the repository depends on it, and it depends on none, making it a true leaf module isolated from the production graph.

This isolation is characteristic of exploratory spike work: `ControlTowerConsumer` provides correlation ID validation and optional custom handler dispatch, yet no composition root wires it into the running system. The module's two files—`__init__.py` and `control_tower_consumer.py`—encapsulate the entire implementation without collaborators or layering constraints, suggesting the spike is either pre-integration or intended as a standalone proof-of-concept for event-driven observability patterns.

For the file-level breakdown of `__init__.py` and `control_tower_consumer.py`, see the **Codebase Guide** entry for this module, which enumerates all source artifacts and their individual purposes within the spike boundary.

_Domain hint: `Event-driven messaging / Control Tower observability for manifest processing`_

## Responsibility

Provides a Kafka-based Control Tower consumer that subscribes to the `skyhigh.manifest.events.v1` topic, deserializes Avro-encoded manifest journey and step events via the schema registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is an isolated spike (HUB-004) with no in-repo consumers or dependencies in the module graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `ControlTowerConsumer`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module, making it a Python package.… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for the Control Tower that subscribes to manifest events (s… | `ControlTowerConsumer`, `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__consumer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
