# Module — `spikes/HUB-004/producer`

_Domain hint: `Event streaming / manifest event publishing (Kafka-based messaging spike)`_

## Responsibility

Provides a Kafka producer package for the HUB-004 spike, responsible for emitting manifest events (journey and step events) to a Kafka topic with Avro serialization. It handles Avro schema loading, message serialization via the schema registry, partition key generation, and payload normalization to conform to the ManifestEventPayload schema. The module is currently isolated in the dependency graph, indicating it functions as a standalone producer component within the spike.

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Collaborators

- `kafka.config`
- `confluent_kafka`
- `confluent_kafka.schema_registry`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This is an empty __init__.py file that marks the 'producer' directory as a Python package, allowi… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer for emitting manifest events (journey and step events) to a… | `KafkaProducer`, `get_kafka_producer` |

---

See also: [Modules index](index.md) — every module in this run.
