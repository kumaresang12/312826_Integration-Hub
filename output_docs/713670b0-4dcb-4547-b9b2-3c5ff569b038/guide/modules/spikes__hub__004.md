# Module — `spikes/HUB-004`

_Domain hint: `Event streaming / messaging infrastructure spike (Kafka event backbone for journey and step manifest events)`_

## Responsibility

Standalone spike (HUB-004) that validates Kafka as the event backbone for the platform. It provides the local infrastructure (Zookeeper, Kafka broker, Schema Registry, Kafka UI via `docker-compose-kafka.yaml`), Python client dependencies (`confluent-kafka`, `avro`), centralized connection settings (`KafkaConfig`), and design documentation (`README.md`, `TOPIC_DESIGN.md`) describing the unified manifest topic for journey and step events, partitioning by journey ID, Avro event schemas, and deprecated topic consolidation. The graph shows this module is isolated — it is an exploratory spike not yet integrated with or imported by other modules.

## Public surface

- `KafkaConfig`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/README.md` | Documentation file describing the HUB-004 spike, which validates Kafka as an event backbone for t… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | This documentation file describes the Kafka topic design for the HUB-004 spike, detailing the uni… | — |
| `spikes/HUB-004/config.py` | Defines configuration settings for Kafka integration by loading environment variables such as boo… | `KafkaConfig` |
| `spikes/HUB-004/docker-compose-kafka.yaml` | This Docker Compose configuration file defines a complete Kafka development stack with Zookeeper… | `zookeeper`, `kafka`, `schema-registry`, … (+1) |
| `spikes/HUB-004/requirements.txt` | Specifies Python package dependencies for the HUB-004 spike project, primarily focused on Kafka c… | — |

---

See also: [Modules index](index.md) — every module in this run.
