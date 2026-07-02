# Module — `spikes/HUB-004/scripts`

_Domain hint: `Kafka/Schema Registry provisioning for manifest event streaming (Skyhigh hub spike)`_

## Responsibility

Provides operational shell scripts for bootstrapping the Kafka infrastructure used in the HUB-004 spike: `create_topics.sh` creates and verifies the `skyhigh.manifest.events.v1` topic (3 partitions, RF=1) via `kafka-topics` inside Docker, and `register_schemas.sh` registers the `manifest_event.avsc` Avro schema under the subject `skyhigh.manifest.events.v1-value` in the Schema Registry by flattening the schema with Python and POSTing it via curl. This module is isolated in the dependency graph and serves as a standalone setup/provisioning utility.

## Public surface

- `create_topics.sh`
- `register_schemas.sh`

## Collaborators

- `Kafka broker (kafka-topics)`
- `Schema Registry HTTP API`
- `manifest_event.avsc`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates a Kafka topic named 'skyhigh.manifest.events.v1' with 3 partitions and… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema (manifest_event.avsc) into a Schema Registry by first… | — |

---

See also: [Modules index](index.md) — every module in this run.
