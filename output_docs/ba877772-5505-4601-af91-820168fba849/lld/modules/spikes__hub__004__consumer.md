# Module — `spikes/HUB-004/consumer` (LLD)

The `spikes/HUB-004/consumer` module implements a Kafka consumer for Control Tower manifest events, exposing `ControlTowerConsumer` and `main` as its public surface. It handles Avro deserialization via Schema Registry, validates correlation IDs on inbound messages, and routes events to pluggable handlers. This is a prototype spike—HUB-004 suggests exploratory work—and the substrate confirms zero fan-in and zero fan-out, meaning no other module in the codebase depends on or is depended upon by this consumer. The isolation is intentional for a spike but signals that integration paths remain unproven.

The module exports two symbols: `ControlTowerConsumer`, the main class encapsulating subscription and message dispatch logic, and `main`, likely a CLI entry point for standalone testing. With no collaborators and no dependency or dependent modules, this is a leaf in the strictest sense—though "leaf" usually implies production integration, whereas this lives under `spikes/`. The lack of coupling makes the prototype easy to evaluate in isolation but also means productionization will require wiring it into a composition root and establishing observability, error-handling contracts, and dependency injection patterns that the spike defers.

For a walkthrough of the two files inside—`__init__.py` and `control_tower_consumer.py`—consult the Codebase Guide entry for `spikes/HUB-004/consumer`, which enumerates file purposes and cross-references related spike modules.

_Domain hint: `Event-driven messaging / Control Tower manifest event consumption (Kafka + Avro)`_

## Responsibility

Provides a Kafka consumer for Control Tower manifest events, subscribing to Avro-encoded topics, deserializing messages via a Schema Registry, validating correlation IDs, and dispatching events to optional custom handlers. This module is isolated in the dependency graph (no internal fan-in/fan-out) and appears to be a standalone spike prototype under HUB-004.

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
| `spikes/HUB-004/consumer/__init__.py` | This file serves as the package initializer for the consumer module. It imports the ControlTowerC… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer for Control Tower that subscribes to manifest events, deser… | `ControlTowerConsumer`, `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__consumer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
