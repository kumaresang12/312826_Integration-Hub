# Module — `spikes/HUB-004/scripts`

_Domain hint: `Kafka/event-streaming infrastructure provisioning for a manifest-events pipeline (Skyhigh hub spike)`_

## Responsibility

Provides shell-based provisioning scripts for the HUB-004 spike's Kafka infrastructure, handling the creation and configuration of the `skyhigh.manifest.events.v1` topic (with defined partitioning, replication, and retention) via Dockerized `kafka-topics.sh`, and registering the corresponding Avro schema from `manifest_event.avsc` under the `skyhigh.manifest.events.v1-value` subject in the Schema Registry via its REST API. This module is isolated in the dependency graph, functioning as standalone operational tooling for spike setup.

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`

## Collaborators

- `docker`
- `kafka-topics.sh`
- `Schema Registry`
- `manifest_event.avsc`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | This shell script creates and configures a Kafka topic named 'skyhigh.manifest.events.v1' with sp… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | Shell script that registers an Avro schema from the manifest_event.avsc file to the Schema Regist… | — |

---

See also: [Modules index](index.md) — every module in this run.
