# Module — `spikes/HUB-004/consumer` (LLD)

The `spikes/HUB-004/consumer` module exposes a Kafka consumer package for Control Tower manifest events, exporting `ControlTowerConsumer` and a `main` entry point. This is a leaf module with zero fan-in and zero fan-out—no other module in the codebase imports it, nor does it import from any neighbouring modules. Its location under `spikes/HUB-004/` and the absence of collaborators confirms this is a standalone prototype, likely validating Schema Registry integration and Avro deserialization patterns before committing to a production topology.

The public surface is intentionally narrow: `ControlTowerConsumer` encapsulates subscription logic, graceful shutdown via signal handling, and correlation-ID validation, while `main` provides a CLI harness. The module manages the full consumer lifecycle but delegates event dispatch to pluggable handlers passed at construction time, keeping business logic decoupled from the transport layer. Because no dependent modules exist in the graph, reviewers should treat this as reference code or a proof-of-concept rather than production infrastructure.

For the complete file manifest and per-file responsibilities within this module, consult the **Codebase Guide** entry for `spikes/HUB-004/consumer`.

_Domain hint: `Event-driven messaging / Kafka consumer for a Control Tower manifest-event system`_

## Responsibility

Provides a Kafka consumer package for Control Tower that subscribes to manifest event topics, deserializes Avro-encoded messages via Schema Registry, validates correlation IDs, and dispatches events to pluggable handlers. Manages consumer lifecycle including graceful shutdown through signal handling. This module is isolated (no intra-project imports or importers in the graph), suggesting it is a standalone spike/prototype under HUB-004.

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
| `spikes/HUB-004/consumer/control_tower_consumer.py` | Implements a Kafka consumer for Control Tower that subscribes to manifest events, deserializes Av… | `ControlTowerConsumer`, `main` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__consumer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
