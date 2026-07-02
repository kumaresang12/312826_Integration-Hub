# Module — `spikes/HUB-004/producer`

_Domain hint: `Event streaming / manifest event publishing (Kafka-based messaging spike, HUB-004)`_

## Responsibility

Provides a Kafka producer package for emitting manifest journey and step events to a Kafka topic. It handles Avro serialization via Schema Registry, event normalization, keyed partitioning, and delivery with error handling and logging. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), operating as a standalone spike component.

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Collaborators

- `confluent_kafka`
- `confluent_kafka.schema_registry`
- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This is an empty __init__.py file that marks the 'producer' directory as a Python package, allowi… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer for emitting manifest events (journey and step events) to a… | `KafkaProducer`, `get_kafka_producer` |

---

See also: [Modules index](index.md) — every module in this run.
