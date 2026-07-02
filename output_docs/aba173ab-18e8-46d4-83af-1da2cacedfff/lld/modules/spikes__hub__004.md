# Module — `spikes/HUB-004` (LLD)

The `spikes/HUB-004` module carries the narrow responsibility of validating Apache Kafka as the event backbone for a manifest event system, isolated from production code. It exposes `KafkaConfig` for connection settings and defines `skyhigh.manifest.events.v1` as the single active topic name—these two symbols constitute the module's public surface, though with zero fan-in they are not yet consumed by dependent modules. The spike is entirely self-contained: `docker-compose-kafka.yaml` provisions Zookeeper, a Kafka broker, Schema Registry, and Kafka UI for local experiments, while `TOPIC_DESIGN.md` documents topic naming conventions and `requirements.txt` pins the Python client libraries.

Because fan-out is also zero, this module has no collaborators and introduces no coupling to the rest of the codebase—a clean leaf spike that neither depends on nor is depended upon by other modules. The absence of dependents suggests the validated design has not yet propagated into integration code; once adoption begins, fan-in will climb and `KafkaConfig` will likely migrate to a shared infrastructure module. Until then, the spike remains a documentation artifact and reference implementation for correlation ID propagation and Avro schema registry integration.

For the five files inside this module—including the README that frames the validation goals and the Docker Compose manifest that makes the local environment reproducible—consult the **Codebase Guide** entry for `spikes/HUB-004`, which enumerates each file's purpose and links to the source.

_Domain hint: `Event streaming / messaging infrastructure spike for manifest event backbone`_

## Responsibility

Isolated spike (HUB-004) that validates Apache Kafka as the event backbone for the manifest event system. It provides a self-contained local development environment via `docker-compose-kafka.yaml` (Zookeeper, Kafka broker, Schema Registry, Kafka UI), centralized connection settings in `KafkaConfig`, topic design documentation establishing `skyhigh.manifest.events.v1` as the single active topic, and experiments around correlation ID propagation and Avro schema registry integration for event versioning.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
