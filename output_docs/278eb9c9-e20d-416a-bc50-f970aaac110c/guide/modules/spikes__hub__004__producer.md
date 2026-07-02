# Module — `spikes/HUB-004/producer`

_Domain hint: `Event streaming / message publishing infrastructure for a manifest event pipeline (spike prototype)`_

## Responsibility

Provides a Kafka producer component (for the HUB-004 spike) that serializes manifest journey/step events using Avro schemas from a schema registry and publishes them to a Kafka topic. Handles schema loading, event normalization, partition key derivation, and delivery confirmation. The module is isolated in the current dependency graph (no other tracked modules import from or depend on it), suggesting it is a standalone spike-level prototype.

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Collaborators

- `kafka.config`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This is an empty Python package initializer file that marks the 'producer' directory as a Python… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer that serializes and publishes manifest events (journey and… | `KafkaProducer`, `get_kafka_producer` |

---

See also: [Modules index](index.md) — every module in this run.
