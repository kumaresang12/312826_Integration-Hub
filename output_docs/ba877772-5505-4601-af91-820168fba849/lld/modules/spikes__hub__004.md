# Module — `spikes/HUB-004` (LLD)

The `spikes/HUB-004` directory houses an isolated exploratory module that prototypes Kafka Event Backbone integration for manifest journey and step events, targeting logistics or shipment orchestration workflows. It exports a Python configuration surface—`KafkaConfig`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, `MANIFEST_EVENTS_TOPIC`, `CONSUMER_GROUP_ID`, and `KAFKA_ENABLED`—designed to connect application code to a local Kafka stack defined in `docker-compose-kafka.yaml` (Zookeeper, broker, Schema Registry, Kafka UI). The topic design in `TOPIC_DESIGN.md` prescribes a single `manifest-events` topic partitioned by manifestId with correlation-ID conventions for observability, while `README.md` and `requirements.txt` complete the setup and dependency story.

With zero fan-in and zero fan-out, this module is a true leaf in the dependency graph: no other modules import its configuration symbols, and it imports nothing beyond its own infrastructure tooling. That isolation signals its status as exploratory scaffolding—a working prototype to validate event-streaming patterns and schema evolution before promotion into the production module graph. The absence of dependents means any changes to `config.py` or the topic schema carry no downstream coupling risk.

Readers seeking the file-level breakdown and individual file purposes should consult the **Codebase Guide** entry for `spikes/HUB-004`, which enumerates all five files and their roles in the spike.

_Domain hint: `Event streaming / manifest lifecycle event backbone (logistics or shipment orchestration)`_

## Responsibility

Isolated spike (HUB-004) prototyping Kafka Event Backbone integration for manifest journey and step events. Provides the local infrastructure definition (`docker-compose-kafka.yaml` with Zookeeper, Kafka broker, Schema Registry, and Kafka UI), Python configuration bindings for connecting to that stack (`config.py`), topic and schema-evolution design documentation (`TOPIC_DESIGN.md`), and setup/verification instructions (`README.md`). It defines the single `manifest-events` topic partitioned by manifestId and establishes correlation-ID conventions for observability. As an isolated spike with no fan-in or fan-out in the graph, it is exploratory scaffolding not yet consumed by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
