# Module — `spikes/HUB-004` (LLD)

The `spikes/HUB-004` directory is an isolated prototyping sandbox carrying the responsibility of exploring Kafka event backbone integration for manifest-based event streaming. It exposes a single public symbol, `KafkaConfig`, which centralizes environment-driven settings for brokers, schema registry, and topic layout. With zero fan-in and zero fan-out, this module has no dependents and imports nothing from the wider codebase—a deliberate isolation that allows the spike to evolve design decisions without coupling risk to production modules.

Inside, `docker-compose-kafka.yaml` orchestrates the full local Kafka stack (Zookeeper, Schema Registry, Kafka UI), while `requirements.txt` pins Avro serialization dependencies for producer prototypes. The design documentation (`README.md`, `TOPIC_DESIGN.md`) details partitioning by manifest ID, correlation ID tracking, and a deliberate migration away from plan-based topics. Because no other module imports `KafkaConfig` or any spike artifacts, this remains a reference implementation—useful for onboarding engineers to the event streaming model but requiring explicit extraction work before any symbols migrate into production layers.

For a complete file listing and per-file purpose statements, consult the **Codebase Guide** entry for `spikes/HUB-004`.

_Domain hint: `Event-driven messaging / Kafka infrastructure spike for manifest event streaming`_

## Responsibility

Isolated spike (HUB-004) exploring integration of a Kafka event backbone for manifest-based event streaming. Provides local infrastructure via Docker Compose (Kafka, Zookeeper, Schema Registry, Kafka UI), a centralized `KafkaConfig` for environment-driven settings, Python dependencies for Avro-serialized producers, and design documentation (`README.md`, `TOPIC_DESIGN.md`) covering topic layout, partitioning by manifest ID, correlation ID tracking, and migration away from plan-based topics. Not imported by other modules — serves as a prototyping and reference sandbox.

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
| `spikes/HUB-004/README.md` | This is a documentation file that describes the HUB-004 spike for integrating a Kafka Event Backb… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | Documentation file describing the Kafka topic design for manifest events, including schema struct… | — |
| `spikes/HUB-004/config.py` | Provides centralized Kafka configuration management for the application by exposing environment-b… | `KafkaConfig` |
| `spikes/HUB-004/docker-compose-kafka.yaml` | Docker Compose configuration file that orchestrates a complete Kafka ecosystem, including Zookeep… | `zookeeper`, `kafka`, `schema-registry`, … (+1) |
| `spikes/HUB-004/requirements.txt` | This requirements file specifies Python package dependencies needed for a Kafka producer implemen… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
