# Module — `spikes/HUB-004/producer` (LLD)

The `spikes/HUB-004/producer` module serves as a standalone Kafka producer component within the HUB-004 spike, responsible for emitting manifest events—journey and step events—to a Kafka topic with Avro serialization via the schema registry. Its public surface exposes `KafkaProducer` and `get_kafka_producer`, providing a tightly scoped interface for event publication. The module depends on external collaborators `confluent_kafka`, `confluent_kafka.schema_registry`, and `kafka.config` for connectivity and serialization, but shows zero fan-in and zero fan-out within the codebase: no other modules depend on it, and it depends on no internal modules. This isolation pattern is characteristic of a spike component—self-contained and deliberately decoupled from production module graphs—allowing experimentation without imposing coupling constraints on the wider system.

The implementation lives in `kafka_producer.py`, which handles schema loading, partition key generation, and payload normalization to conform to the ManifestEventPayload schema. Because this module has no dependent modules, changes to its public surface or internal logic carry no ripple risk to other parts of the codebase; conversely, it cannot be reused elsewhere without explicit integration work. For readers evaluating whether to promote this spike to production, note that the current topology positions it as a leaf producer with no inbound dependencies—integration would require establishing fan-in from application-layer modules that need to publish manifest events. Consult the Codebase Guide entry for `spikes/HUB-004/producer` for the complete file listing and per-file responsibilities.

_Domain hint: `Event streaming / manifest event publishing (Kafka-based messaging spike)`_

## Responsibility

Provides a Kafka producer package for the HUB-004 spike, responsible for emitting manifest events (journey and step events) to a Kafka topic with Avro serialization. It handles Avro schema loading, message serialization via the schema registry, partition key generation, and payload normalization to conform to the ManifestEventPayload schema. The module is currently isolated in the dependency graph, indicating it functions as a standalone producer component within the spike.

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
| `spikes/HUB-004/producer/__init__.py` | This is an empty __init__.py file that marks the 'producer' directory as a Python package, allowi… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer for emitting manifest events (journey and step events) to a… | `KafkaProducer`, `get_kafka_producer` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__producer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
