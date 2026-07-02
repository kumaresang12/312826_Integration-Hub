# Module — `spikes/HUB-004/scripts`

_Domain hint: `Event streaming infrastructure setup (Kafka topic and Avro schema provisioning for manifest events)`_

## Responsibility

Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike. `create_topics.sh` provisions the `skyhigh.manifest.events.v1` topic (3 partitions) via a dockerized `kafka-topics` CLI and lists topics for verification, while `register_schemas.sh` registers the corresponding Avro schema (`manifest_event.avsc`) under the subject `skyhigh.manifest.events.v1-value` against a Schema Registry via `curl`. The module is isolated in the dependency graph and functions as standalone setup tooling.

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`

## Collaborators

- `docker`
- `Kafka broker`
- `Schema Registry`
- `manifest_event.avsc`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates a Kafka topic named 'skyhigh.manifest.events.v1' with 3 partitions and… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema (manifest_event.avsc) to a Schema Registry under the s… | — |

---

See also: [Modules index](index.md) — every module in this run.
