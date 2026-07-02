# Module — `spikes/HUB-004`

_Domain hint: `Event-driven messaging / Kafka infrastructure spike for manifest event streaming`_

## Responsibility

Isolated spike (HUB-004) exploring integration of a Kafka event backbone for manifest-based event streaming. Provides local infrastructure via Docker Compose (Kafka, Zookeeper, Schema Registry, Kafka UI), a centralized `KafkaConfig` for environment-driven settings, Python dependencies for Avro-serialized producers, and design documentation (`README.md`, `TOPIC_DESIGN.md`) covering topic layout, partitioning by manifest ID, correlation ID tracking, and migration away from plan-based topics. Not imported by other modules — serves as a prototyping and reference sandbox.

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

See also: [Modules index](index.md) — every module in this run.
