# Module — `spikes/HUB-004/producer`

_Domain hint: `Event streaming / message publishing for a manifest-tracking domain (journey and step lifecycle events)`_

## Responsibility

Provides a Kafka producer component for emitting manifest events (journey and step events) to a Kafka topic using Avro serialization with schema registry integration. It handles Avro schema loading, message key generation, payload normalization, and delivery callbacks. This module appears isolated in the dependency graph (no fan-in/fan-out captured), suggesting it is a standalone spike component that internally references a `kafka.config` module for configuration.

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
| `spikes/HUB-004/producer/__init__.py` | This file serves as a package initializer for the 'producer' module, making it a Python package.… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer for emitting manifest events (journey and step events) to a… | `KafkaProducer`, `get_kafka_producer` |

---

See also: [Modules index](index.md) — every module in this run.
