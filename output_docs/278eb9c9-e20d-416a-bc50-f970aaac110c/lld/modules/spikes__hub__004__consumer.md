# Module — `spikes/HUB-004/consumer` (LLD)

The `spikes/HUB-004/consumer` module implements a Kafka consumer for Control Tower manifest events, handling Avro deserialization via Schema Registry, correlation ID validation, and optional event handler dispatch. Its public surface exports `ControlTowerConsumer` and a `main` entry point, both defined in `control_tower_consumer.py`. The substrate shows zero fan-in and zero fan-out to other project modules, confirming this is a self-contained spike rather than integrated infrastructure—readers should expect no dependencies on shared libraries and no downstream consumers within the codebase.

Because this module has no collaborators and no dependents, it carries no coupling risk but also contributes nothing to other modules' capabilities. The isolation is consistent with exploratory work under HUB-004, likely evaluating Control Tower integration patterns before promotion to production packages. Engineers onboarding to event-driven workflows will find the implementation pedagogically clean, though any hardcoded topic names or handler stubs signal prototype boundaries that would need refactoring for reuse.

For the two files inside this module and their individual responsibilities, consult the **Codebase Guide** entry for `spikes/HUB-004/consumer`.

_Domain hint: `Control Tower event streaming / Kafka-based manifest event consumption`_

## Responsibility

Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module appears isolated in the dependency graph (no fan-in or fan-out to other project modules), suggesting it's a standalone spike/prototype under HUB-004.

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
| `spikes/HUB-004/consumer/__init__.py` | This is a package initialization file for the consumer module. It imports the ControlTowerConsume… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for Control Tower that subscribes to manifest events, deser… | `ControlTowerConsumer`, `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__consumer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
