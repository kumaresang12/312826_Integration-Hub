# Module — `spikes/HUB-004`

_Domain hint: `Event streaming / messaging infrastructure spike for manifest event backbone`_

## Responsibility

Isolated spike (HUB-004) that validates Apache Kafka as the event backbone for the manifest event system. It provides a self-contained local development environment via `docker-compose-kafka.yaml` (Zookeeper, Kafka broker, Schema Registry, Kafka UI), centralized connection settings in `KafkaConfig`, topic design documentation establishing `skyhigh.manifest.events.v1` as the single active topic, and experiments around correlation ID propagation and Avro schema registry integration for event versioning.

## Public surface

- `KafkaConfig`
- `skyhigh.manifest.events.v1`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/README.md` | Documents the HUB-004 spike, which validates Kafka as an event backbone for the system. It focuse… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | Documents the Kafka topic design for the manifest event system, specifying that skyhigh.manifest.… | — |
| `spikes/HUB-004/config.py` | This file defines Kafka configuration settings for the HUB-004 spike, including broker addresses,… | `KafkaConfig` |
| `spikes/HUB-004/docker-compose-kafka.yaml` | Defines a Docker Compose configuration for setting up a complete local Kafka development environm… | `zookeeper`, `kafka`, `schema-registry`, … (+1) |
| `spikes/HUB-004/requirements.txt` | This file specifies the Python package dependencies required for Kafka and Avro functionality in… | — |

---

See also: [Modules index](index.md) — every module in this run.
