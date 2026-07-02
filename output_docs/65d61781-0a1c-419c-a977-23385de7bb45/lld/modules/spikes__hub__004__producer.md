# Module — `spikes/HUB-004/producer` (LLD)

The `spikes/HUB-004/producer` module provides a Kafka producer implementation for emitting manifest journey and step events with Avro serialization and schema registry integration. Its public surface exposes two symbols: `KafkaProducer` (the producer class) and `get_kafka_producer` (a factory or accessor function). This module collaborates exclusively with external dependencies — `confluent_kafka`, `confluent_kafka.schema_registry`, and `kafka.config` — and shows zero fan-in and zero fan-out to other tracked modules in the system, confirming its status as a spike-scoped prototype.

Because this module is isolated within the HUB-004 spike directory, it functions as both a leaf and an island: no internal modules depend on it, and it depends on no internal modules. The encapsulation of schema loading, payload normalization, message key generation, and delivery callbacks suggests a self-contained experiment, likely intended for evaluation before integration into the broader codebase. Readers should note that this isolation means the producer cannot yet be discovered or composed by modules outside the spike boundary, which may inform decisions about promotion or deletion once the spike concludes.

For the complete file listing and detailed file-level responsibilities within this module, consult the Codebase Guide entry for `spikes/HUB-004/producer`.

_Domain hint: `Event streaming / messaging infrastructure for manifest event publishing`_

## Responsibility

Provides a Kafka producer module for emitting manifest journey and step events to Kafka topics using Avro serialization with schema registry integration. Encapsulates schema loading, payload normalization, message key generation, and delivery callbacks. This module is currently isolated within the HUB-004 spike, with no internal fan-in or fan-out to other tracked modules.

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
| `spikes/HUB-004/producer/__init__.py` | This is an empty Python package initializer file for the 'producer' module. It marks the director… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file provides a Kafka producer implementation for emitting manifest events (journey and step… | `KafkaProducer`, `get_kafka_producer` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__producer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
