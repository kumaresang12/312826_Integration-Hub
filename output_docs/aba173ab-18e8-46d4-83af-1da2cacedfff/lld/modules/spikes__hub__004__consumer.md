# Module — `spikes/HUB-004/consumer` (LLD)

The `spikes/HUB-004/consumer` module implements a Kafka-based Control Tower consumer that subscribes to manifest event topics, deserializes Avro-encoded messages via Schema Registry, and validates correlation IDs before dispatching to optional handlers. With a fan-in and fan-out both at zero, this module sits in complete isolation within the dependency graph—no intra-project modules depend on it, and it depends on none in return. Its two-symbol public surface, `ControlTowerConsumer` and `main`, signals a spike artifact with a minimal executable entry point rather than a library surface intended for reuse.

The absence of collaborators and the module's placement under `spikes/` reinforce that this is exploratory code, not production infrastructure. A reader navigating the codebase should treat it as a proof-of-concept for event-driven manifest pipelines rather than an integration point for other subsystems. The isolated topology means changes here carry zero ripple risk to the rest of the system, though any future productionization would require explicit wiring into a composition root and likely broader schema-sharing patterns.

For file-level detail—including the `__init__.py` re-export and the `control_tower_consumer.py` implementation—consult the **Codebase Guide** entry for `spikes/HUB-004/consumer`, which enumerates both files and their individual purposes within this self-contained spike.

_Domain hint: `Event-driven messaging / Kafka consumer for a Control Tower manifest event pipeline (spike prototype)`_

## Responsibility

Provides a Kafka-based Control Tower consumer for the HUB-004 spike that subscribes to manifest event topics, deserializes Avro-encoded messages via the Schema Registry, validates correlation IDs, and dispatches events to optional custom handlers. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), functioning as a standalone spike artifact.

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
| `spikes/HUB-004/consumer/__init__.py` | This is an initialization file for the consumer package that imports the ControlTowerConsumer cla… | `ControlTowerConsumer` |
| `spikes/HUB-004/consumer/control_tower_consumer.py` | This file implements a Kafka consumer specifically for Control Tower that subscribes to manifest… | `ControlTowerConsumer`, `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__consumer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
