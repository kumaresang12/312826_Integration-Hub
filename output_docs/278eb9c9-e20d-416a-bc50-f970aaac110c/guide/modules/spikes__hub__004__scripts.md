# Module — `spikes/HUB-004/scripts`

_Domain hint: `Event streaming / Kafka infrastructure provisioning for the Skyhigh manifest events pipeline`_

## Responsibility

Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure, handling one-time setup tasks: creating the `skyhigh.manifest.events.v1` Kafka topic (with 3 partitions, supporting both Dockerized and local Kafka via `kafka-topics.sh`/`kafka-topics`) and registering the corresponding Avro schema (`manifest_event.avsc`) under subject `skyhigh.manifest.events.v1-value` with the Confluent Schema Registry over HTTP. This module is isolated with no code-level collaborators; it is intended to be invoked manually or by deployment tooling to prepare the messaging substrate before producers/consumers run.

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `skyhigh.manifest.events.v1`
- `skyhigh.manifest.events.v1-value`

## Collaborators

- `Kafka broker (kafka-topics CLI)`
- `Confluent Schema Registry`
- `manifest_event.avsc`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates and lists a Kafka topic named 'skyhigh.manifest.events.v1' with 3 parti… | `run_create`, `run_list`, `skyhigh.manifest.events.v1` |
| `spikes/HUB-004/scripts/register_schemas.sh` | Bash script that registers an Avro schema (manifest_event.avsc) with a Schema Registry service un… | — |

---

See also: [Modules index](index.md) — every module in this run.
