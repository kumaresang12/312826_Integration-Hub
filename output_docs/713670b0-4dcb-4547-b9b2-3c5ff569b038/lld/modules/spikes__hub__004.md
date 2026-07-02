# Module — `spikes/HUB-004` (LLD)

The `spikes/HUB-004` directory holds an exploratory validation spike that evaluates Kafka as the platform's event backbone for journey and step manifest events. It exports a single `KafkaConfig` symbol, which centralizes broker connection settings loaded from environment variables, yet the module's fan-in remains zero — no production modules currently import this configuration or depend on this spike. This isolation is deliberate: the substrate includes a complete local development stack (`docker-compose-kafka.yaml` defining Zookeeper, broker, Schema Registry, and Kafka UI) alongside design documentation (`README.md`, `TOPIC_DESIGN.md`) that proposes a unified manifest topic partitioned by journey ID, Avro event schemas, and the consolidation of deprecated topics.

Because the module has zero fan-out and zero collaborators, it represents a leaf node awaiting integration decisions. The public surface is minimal by design — `KafkaConfig` offers the future composition root a convenient injection point once the spike graduates to production infrastructure. The five files include both operational assets (Docker Compose, Python dependencies in `requirements.txt` with `confluent-kafka` and `avro`) and architectural proposals (`TOPIC_DESIGN.md` detailing partitioning and schema strategies), signaling that this module blends runnable infrastructure with decision artifacts for review.

For the complete file manifest and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-004`.

_Domain hint: `Event streaming / messaging infrastructure spike (Kafka event backbone for journey and step manifest events)`_

## Responsibility

Standalone spike (HUB-004) that validates Kafka as the event backbone for the platform. It provides the local infrastructure (Zookeeper, Kafka broker, Schema Registry, Kafka UI via `docker-compose-kafka.yaml`), Python client dependencies (`confluent-kafka`, `avro`), centralized connection settings (`KafkaConfig`), and design documentation (`README.md`, `TOPIC_DESIGN.md`) describing the unified manifest topic for journey and step events, partitioning by journey ID, Avro event schemas, and deprecated topic consolidation. The graph shows this module is isolated — it is an exploratory spike not yet integrated with or imported by other modules.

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
| `spikes/HUB-004/README.md` | Documentation file describing the HUB-004 spike, which validates Kafka as an event backbone for t… | — |
| `spikes/HUB-004/TOPIC_DESIGN.md` | This documentation file describes the Kafka topic design for the HUB-004 spike, detailing the uni… | — |
| `spikes/HUB-004/config.py` | Defines configuration settings for Kafka integration by loading environment variables such as boo… | `KafkaConfig` |
| `spikes/HUB-004/docker-compose-kafka.yaml` | This Docker Compose configuration file defines a complete Kafka development stack with Zookeeper… | `zookeeper`, `kafka`, `schema-registry`, … (+1) |
| `spikes/HUB-004/requirements.txt` | Specifies Python package dependencies for the HUB-004 spike project, primarily focused on Kafka c… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
