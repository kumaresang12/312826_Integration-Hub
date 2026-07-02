# Module — `spikes/HUB-004/producer`

_Domain hint: `Event streaming / messaging infrastructure for manifest event publishing`_

## Responsibility

Provides a Kafka producer module for emitting manifest journey and step events to Kafka topics using Avro serialization with schema registry integration. Encapsulates schema loading, payload normalization, message key generation, and delivery callbacks. This module is currently isolated within the HUB-004 spike, with no internal fan-in or fan-out to other tracked modules.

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
| `spikes/HUB-004/producer/__init__.py` | This is an empty Python package initializer file for the 'producer' module. It marks the director… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file provides a Kafka producer implementation for emitting manifest events (journey and step… | `KafkaProducer`, `get_kafka_producer` |

---

See also: [Modules index](index.md) — every module in this run.
