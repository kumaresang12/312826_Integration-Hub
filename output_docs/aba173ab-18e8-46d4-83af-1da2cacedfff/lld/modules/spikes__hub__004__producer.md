# Module — `spikes/HUB-004/producer` (LLD)

The `spikes/HUB-004/producer` module exists as an isolated proof-of-concept—zero fan-in and zero fan-out confirm it has no integration points within the tracked codebase graph. Its responsibility centers on publishing manifest events (journey and step lifecycle signals) to Kafka using Avro serialization backed by a schema registry, with tenant/journey/step-based partitioning logic baked into the producer abstraction. This isolation is typical of spike modules: engineers can validate the event streaming contract and schema registry integration without disturbing production paths or introducing premature coupling.

The public surface exposes `KafkaProducer` and `get_kafka_producer`, which together encapsulate schema loading, payload normalization, and partition key derivation. Both symbols live in `kafka_producer.py`, and the module pulls in external collaborators `kafka.config` and `confluent_kafka` to wire up the producer client and serialization stack. The lack of any dependent modules means no other component currently consumes this API—expected for a spike, but worth flagging if the work graduates to mainline code and still shows zero fan-in, suggesting dead or underutilized infrastructure.

For a walkthrough of the two files in this directory—including the package initializer and the producer implementation—consult the **Codebase Guide** entry for `spikes/HUB-004/producer`, which enumerates each file's purpose and highlights the schema-loading and partitioning mechanics embedded in `kafka_producer.py`.

_Domain hint: `Event streaming / manifest event publishing (journey and step lifecycle events)`_

## Responsibility

Provides a Kafka producer for publishing manifest events (journey and step events) to a Kafka topic with Avro serialization backed by a schema registry. Handles schema loading, tenant/journey/step-based partitioning, and payload normalization. This module appears to be an isolated spike (no fan-in/fan-out in the graph), likely serving as a proof-of-concept for HUB-004.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `KafkaProducer`
- `get_kafka_producer`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/producer/__init__.py` | This is an empty package initializer file for the 'producer' module. It marks the directory as a… | — |
| `spikes/HUB-004/producer/kafka_producer.py` | This file implements a Kafka producer that publishes manifest events (journey and step events) to… | `KafkaProducer`, `get_kafka_producer` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__producer.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
