# Module — `spikes/HUB-004/producer` (LLD)

The `spikes/HUB-004/producer` module furnishes a Kafka producer abstraction for emitting manifest journey and step events, with Avro serialization backed by Schema Registry and keyed partitioning for ordering guarantees. Its public surface — `KafkaProducer` and `get_kafka_producer` — depends on the `confluent_kafka` and `confluent_kafka.schema_registry` libraries, plus a sibling `kafka.config` module, but exhibits zero intra-project fan-in and zero fan-out, marking it as a leaf module and indicating its spike status within the HUB-004 exploration. The isolation is architectural: no other module in the codebase consumes or extends this producer, so refactoring or promotion to production would require explicit integration points.

The lack of dependent modules means this code is currently dead to the rest of the system unless invoked by a script or test harness outside the module graph. The two-file structure (`__init__.py` and `kafka_producer.py`) keeps the implementation compact, with event normalization, delivery callbacks, and error handling concentrated in `kafka_producer.py`. Readers should treat this as experimental infrastructure — the responsibility summary flags it as a spike component, and the absence of reverse dependencies confirms it has not yet been lifted into steady-state application code.

For a file-level breakdown of this module's contents, consult the Codebase Guide entry for `spikes/HUB-004/producer`.

_Domain hint: `Event streaming / manifest event publishing (Kafka-based messaging spike, HUB-004)`_

## Responsibility

Provides a Kafka producer package for emitting manifest journey and step events to a Kafka topic. It handles Avro serialization via Schema Registry, event normalization, keyed partitioning, and delivery with error handling and logging. This module is isolated in the dependency graph (no intra-project fan-in or fan-out), operating as a standalone spike component.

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
