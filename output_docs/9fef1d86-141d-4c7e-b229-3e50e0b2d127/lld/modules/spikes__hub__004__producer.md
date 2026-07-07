# Module — `spikes/HUB-004/producer` (LLD)

The `spikes/HUB-004/producer` module encapsulates a Kafka producer component responsible for emitting manifest lifecycle events—specifically journey and step events—to a Kafka topic using Avro serialization backed by a schema registry. Its two-symbol public surface, `KafkaProducer` and `get_kafka_producer`, suggests a factory pattern where `get_kafka_producer` returns a configured producer instance and `KafkaProducer` exposes the production interface for Avro-encoded message delivery. The module leans on `kafka.config` for cluster configuration, `confluent_kafka` for the underlying producer client, and `confluent_kafka.schema_registry` for schema resolution and payload normalization, making schema evolution traceable at the serialization boundary.

With zero fan-in and zero fan-out, this module sits as a leaf in the dependency graph—no other module in the codebase depends on it, and it depends on no sibling modules. This isolation is consistent with spike work: the `spikes/HUB-004` namespace signals exploratory or prototype code that hasn't yet been integrated into the production module graph. The lack of dependents means changes here carry no ripple risk, but also flags that the producer's capabilities are not yet consumed by any orchestration or application layer within the system. For deployment or integration planning, this module would need explicit wiring into a composition root before it can participate in the runtime event pipeline.

The Codebase Guide entry for `spikes/HUB-004/producer` enumerates the two files that implement schema loading, key generation, and delivery callbacks.

_Domain hint: `Event streaming / message publishing for a manifest-tracking domain (journey and step lifecycle events)`_

## Responsibility

Provides a Kafka producer component for emitting manifest events (journey and step events) to a Kafka topic using Avro serialization with schema registry integration. It handles Avro schema loading, message key generation, payload normalization, and delivery callbacks. This module appears isolated in the dependency graph (no fan-in/fan-out captured), suggesting it is a standalone spike component that internally references a `kafka.config` module for configuration.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This file serves as a package initializer for the 'producer' module, making it a Python package.… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer for emitting manifest events (journey and step events) to a… | `KafkaProducer`, `get_kafka_producer` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__producer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
