# Module — `spikes/HUB-004/producer`

_Domain hint: `Event streaming / manifest event publishing (journey and step lifecycle events)`_

## Responsibility

Provides a Kafka producer for publishing manifest events (journey and step events) to a Kafka topic with Avro serialization backed by a schema registry. Handles schema loading, tenant/journey/step-based partitioning, and payload normalization. This module appears to be an isolated spike (no fan-in/fan-out in the graph), likely serving as a proof-of-concept for HUB-004.

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Collaborators

- `kafka.config`
- `confluent_kafka`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This is an empty package initializer file for the 'producer' module. It marks the directory as a… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer that publishes manifest events (journey and step events) to… | `KafkaProducer`, `get_kafka_producer` |

---

See also: [Modules index](index.md) — every module in this run.
