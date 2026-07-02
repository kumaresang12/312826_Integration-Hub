# Module — `spikes/HUB-004`

_Domain hint: `Event-driven messaging infrastructure / manifest lifecycle event streaming`_

## Responsibility

Isolated spike (HUB-004) prototyping Kafka Event Backbone Integration for event-driven communication between microservices. Contains a local Kafka development stack (Zookeeper, broker, Schema Registry, Kafka UI) via Docker Compose, centralized Kafka configuration, topic design documentation for manifest journey/step events with partitioning by manifest ID, and Python dependencies for Kafka/Avro clients. Not imported by other modules — serves as an exploratory reference implementation.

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

See also: [Modules index](index.md) — every module in this run.
