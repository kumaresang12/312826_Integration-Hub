# Module — `spikes/HUB-004/consumer` (LLD)

The `spikes/HUB-004/consumer` module implements a standalone Kafka consumer for ingesting Control Tower manifest events, exposing `ControlTowerConsumer` and `main` as its public surface. This module sits in complete isolation within the dependency graph—zero fan-in and zero fan-out—signaling it functions as a self-contained prototype for the HUB-004 spike rather than an integrated component of the broader system. The consumer subscribes to manifest event topics, deserializes Avro-encoded payloads via Schema Registry, validates correlation IDs, and routes journey and step events to pluggable handlers, providing a concrete exploration of event-driven orchestration patterns without coupling to production modules.

The absence of any collaborators or dependents means engineers working in this module encounter no layering constraints or transitive dependency considerations; it operates as a terminal leaf in the architecture. While this isolation suits rapid experimentation, it also implies that integrating this consumer into a production workflow will require deliberate work to establish appropriate fan-in from configuration or orchestration layers and fan-out to downstream event handlers. The two files in `spikes/HUB-004/consumer/control_tower_consumer.py` and `__init__.py` encapsulate all consumer logic and package initialization, keeping the spike's footprint minimal.

For the complete file manifest and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-004/consumer`.

_Domain hint: `Event-driven orchestration / Control Tower manifest event consumption (Kafka + Avro messaging)`_

## Responsibility

Provides a standalone Kafka consumer for the Control Tower spike (HUB-004) that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches journey and step events from compiled manifests through configurable handlers. This module is isolated in the dependency graph (no internal fan-in or fan-out), indicating it operates as a self-contained spike/prototype for consuming manifest events.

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
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module, establishing the consumer pa… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for the Control Tower that subscribes to manifest events, d… | `ControlTowerConsumer`, `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__consumer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
