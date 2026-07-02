# Module — `spikes/HUB-004` (LLD)

The `spikes/HUB-004` module is an isolated spike with zero fan-in and zero fan-out, serving as a reference implementation for Kafka-based event-driven communication between microservices. Its single exported symbol, `KafkaConfig`, provides centralized broker configuration by reading environment variables, though no other module currently imports it. The spike bundles a complete local Kafka stack—Zookeeper, broker, Schema Registry, and UI—via `docker-compose-kafka.yaml`, alongside `TOPIC_DESIGN.md` documenting manifest journey and step event topics partitioned by manifest ID.

Because this module sits outside the dependency graph, it functions purely as exploratory infrastructure: engineers evaluating event backbone patterns can run the Docker Compose environment and examine `config.py` for connection scaffolding without risk of coupling to production code. The spike includes Python dependencies for Kafka and Avro clients in `requirements.txt`, positioning it as a self-contained prototype rather than a reusable library. This isolation is intentional—spikes exist to validate architectural hypotheses before committing to integration—but it also means any production adoption will require deliberate extraction and promotion of `KafkaConfig` or its equivalents into a shared module with non-zero fan-in.

For the complete file listing and individual file purposes within `spikes/HUB-004`, see the corresponding entry in the Codebase Guide.

_Domain hint: `Event-driven messaging infrastructure / manifest lifecycle event streaming`_

## Responsibility

Isolated spike (HUB-004) prototyping Kafka Event Backbone Integration for event-driven communication between microservices. Contains a local Kafka development stack (Zookeeper, broker, Schema Registry, Kafka UI) via Docker Compose, centralized Kafka configuration, topic design documentation for manifest journey/step events with partitioning by manifest ID, and Python dependencies for Kafka/Avro clients. Not imported by other modules — serves as an exploratory reference implementation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 1 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `KafkaConfig`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/README.md` | Documentation file describing the HUB-004 spike for Kafka Event Backbone Integration. It provides… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | Documentation file describing the Kafka topic design for manifest journey and step events. It def… | — |
| `spikes/HUB-004/config.py` | Provides centralized Kafka configuration settings by reading environment variables or falling bac… | `KafkaConfig` |
| `spikes/HUB-004/docker-compose-kafka.yaml` | Defines a Docker Compose configuration for setting up a complete Kafka development environment, i… | — |
| `spikes/HUB-004/requirements.txt` | This requirements file specifies Python package dependencies for a project that works with Apache… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
