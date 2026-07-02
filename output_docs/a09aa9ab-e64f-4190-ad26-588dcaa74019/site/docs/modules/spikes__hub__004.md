# Module — `spikes/HUB-004`

_Domain hint: `Event streaming / observability infrastructure spike`_

## Responsibility

Standalone spike (HUB-004) exploring Kafka event backbone integration for event-driven observability with Temporal workflows. Provides local Kafka infrastructure via Docker Compose (Zookeeper, broker, Schema Registry, Kafka UI), Python configuration for connecting producers/consumers, and design documentation for manifest journey and step event topics including naming, partitioning, and schema evolution. Isolated from the rest of the codebase — serves as a reference prototype and design record rather than production-integrated code.

## Public surface

- `KafkaConfig`
- `KAFKA_BOOTSTRAP_SERVERS`
- `SCHEMA_REGISTRY_URL`
- `MANIFEST_EVENTS_TOPIC`
- `CONSUMER_GROUP_ID`
- `KAFKA_ENABLED`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/README.md` | Documents the Kafka Event Backbone Integration experiment (HUB-004), detailing setup instructions… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | Documents the Kafka topic design for manifest journey and step events, including naming conventio… | — |
| `spikes/HUB-004/config.py` | This file defines Kafka configuration settings by loading connection parameters, topic names, con… | `KafkaConfig`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, … (+3) |
| `spikes/HUB-004/docker-compose-kafka.yaml` | This file defines a Docker Compose configuration for a complete Kafka development environment. It… | — |
| `spikes/HUB-004/requirements.txt` | Specifies Python package dependencies required for a Kafka integration spike, including the confl… | — |

---

See also: [Modules index](index.md) — every module in this run.
