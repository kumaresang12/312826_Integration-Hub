# Module — `spikes/HUB-004/scripts`

_Domain hint: `Kafka/event-streaming infrastructure provisioning for a manifest-events pipeline`_

## Responsibility

Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike: creating the `skyhigh.manifest.events.v1` topic with the desired partition and retention configuration, and registering the corresponding Avro schema (`manifest_event.avsc`) with the Confluent Schema Registry under the `-value` subject. This module is isolated in the dependency graph and serves as a one-shot setup utility for the spike environment.

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`
- `skyhigh.manifest.events.v1`

## Collaborators

- `Kafka broker (kafka-topics CLI)`
- `Schema Registry REST API`
- `manifest_event.avsc`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | This shell script is responsible for creating a Kafka topic named 'skyhigh.manifest.events.v1' wi… | `run_create`, `run_list`, `skyhigh.manifest.events.v1` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema (manifest_event.avsc) with a Schema Registry by postin… | — |

---

See also: [Modules index](index.md) — every module in this run.
