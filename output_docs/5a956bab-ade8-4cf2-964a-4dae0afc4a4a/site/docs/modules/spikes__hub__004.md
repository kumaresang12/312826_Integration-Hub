# Module — `spikes/HUB-004`

_Domain hint: `Event streaming / manifest lifecycle event backbone (logistics or shipment orchestration)`_

## Responsibility

Isolated spike (HUB-004) prototyping Kafka Event Backbone integration for manifest journey and step events. Provides the local infrastructure definition (`docker-compose-kafka.yaml` with Zookeeper, Kafka broker, Schema Registry, and Kafka UI), Python configuration bindings for connecting to that stack (`config.py`), topic and schema-evolution design documentation (`TOPIC_DESIGN.md`), and setup/verification instructions (`README.md`). It defines the single `manifest-events` topic partitioned by manifestId and establishes correlation-ID conventions for observability. As an isolated spike with no fan-in or fan-out in the graph, it is exploratory scaffolding not yet consumed by other modules.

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
| `spikes/HUB-004/README.md` | Documentation file for the HUB-004 spike that describes the Kafka Event Backbone Integration setu… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | Documents the Kafka topic design for manifest journey and step events. Specifies the single manif… | — |
| `spikes/HUB-004/config.py` | This file defines configuration settings for Kafka integration, including connection parameters (… | `KafkaConfig`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, … (+3) |
| `spikes/HUB-004/docker-compose-kafka.yaml` | Docker Compose configuration file that defines a complete Kafka ecosystem with Zookeeper for coor… | — |
| `spikes/HUB-004/requirements.txt` | Declares Python package dependencies for a project that uses Confluent Kafka with Avro serializat… | — |

---

See also: [Modules index](index.md) — every module in this run.
