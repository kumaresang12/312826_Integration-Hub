# Module — `spikes/HUB-004` (LLD)

The `spikes/HUB-004` module is a self-contained prototype exploring Kafka event backbone integration for event-driven observability alongside Temporal workflows. It exists entirely in isolation—zero fan-in, zero fan-out, no dependent or dependency modules—serving as a design reference and feasibility study rather than production-integrated infrastructure. The module packages local Kafka stack orchestration (Zookeeper, broker, Schema Registry, Kafka UI) in `docker-compose-kafka.yaml`, connection configuration via `config.py`, and event topic design documentation in `TOPIC_DESIGN.md` that covers manifest journey and step event schemas, partitioning strategies, and naming conventions.

The public surface exports six symbols: `KafkaConfig`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, `MANIFEST_EVENTS_TOPIC`, `CONSUMER_GROUP_ID`, and `KAFKA_ENABLED`. These names are intended for reference by future integration work, not for runtime import from other modules. The spike's isolation prevents premature coupling to the rest of the codebase while the event backbone design matures. Because this module has zero collaborators and no inbound dependents, changes remain local and non-breaking—an intentional design decision for exploratory work.

For the complete file listing, including `README.md` setup instructions and `requirements.txt` dependencies, consult the Codebase Guide entry for `spikes/HUB-004`.

_Domain hint: `Event streaming / observability infrastructure spike`_

## Responsibility

Standalone spike (HUB-004) exploring Kafka event backbone integration for event-driven observability with Temporal workflows. Provides local Kafka infrastructure via Docker Compose (Zookeeper, broker, Schema Registry, Kafka UI), Python configuration for connecting producers/consumers, and design documentation for manifest journey and step event topics including naming, partitioning, and schema evolution. Isolated from the rest of the codebase — serves as a reference prototype and design record rather than production-integrated code.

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
| `spikes/HUB-004/README.md` | Documents the Kafka Event Backbone Integration experiment (HUB-004), detailing setup instructions… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | Documents the Kafka topic design for manifest journey and step events, including naming conventio… | — |
| `spikes/HUB-004/config.py` | This file defines Kafka configuration settings by loading connection parameters, topic names, con… | `KafkaConfig`, `KAFKA_BOOTSTRAP_SERVERS`, `SCHEMA_REGISTRY_URL`, … (+3) |
| `spikes/HUB-004/docker-compose-kafka.yaml` | This file defines a Docker Compose configuration for a complete Kafka development environment. It… | — |
| `spikes/HUB-004/requirements.txt` | Specifies Python package dependencies required for a Kafka integration spike, including the confl… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
