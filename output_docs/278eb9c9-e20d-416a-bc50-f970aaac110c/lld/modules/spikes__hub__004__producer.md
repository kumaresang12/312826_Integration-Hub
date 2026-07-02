# Module — `spikes/HUB-004/producer` (LLD)

The `spikes/HUB-004/producer` module encapsulates Kafka event publishing for a manifest journey and step pipeline, exposing `KafkaProducer` and `get_kafka_producer` as its public surface. It handles Avro schema retrieval from a registry, event normalization, partition key derivation, and delivery confirmation—typical concerns for a spike exploring event streaming patterns. The implementation resides in `kafka_producer.py`, with the module collaborating only with `kafka.config` for broker configuration.

Both fan-in and fan-out are zero: no tracked module in the current codebase imports from `producer`, and `producer` itself has no recorded dependencies on other tracked modules. This isolation signals that HUB-004 remains a prototype experiment, not yet integrated into the production dependency graph. Readers evaluating whether to promote this code should note that merging will create new coupling—likely to shared configuration and domain event types—and may shift `producer` from a leaf module to a component with non-trivial fan-in if multiple publishers adopt the same factory.

For the two files inside this module, their individual purposes and degradation status, consult the **Codebase Guide** entry for `spikes/HUB-004/producer`.

_Domain hint: `Event streaming / message publishing infrastructure for a manifest event pipeline (spike prototype)`_

## Responsibility

Provides a Kafka producer component (for the HUB-004 spike) that serializes manifest journey/step events using Avro schemas from a schema registry and publishes them to a Kafka topic. Handles schema loading, event normalization, partition key derivation, and delivery confirmation. The module is isolated in the current dependency graph (no other tracked modules import from or depend on it), suggesting it is a standalone spike-level prototype.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This is an empty Python package initializer file that marks the 'producer' directory as a Python… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer that serializes and publishes manifest events (journey and… | `KafkaProducer`, `get_kafka_producer` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__producer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
