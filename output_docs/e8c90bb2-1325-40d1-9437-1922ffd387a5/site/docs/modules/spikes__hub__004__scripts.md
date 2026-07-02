# Module — `spikes/HUB-004/scripts`

_Domain hint: `Event streaming / Kafka infrastructure provisioning for a manifest-events pipeline`_

## Responsibility

Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure: `create_topics.sh` creates and lists the `skyhigh.manifest.events.v1` Kafka topic (via `docker exec` or local `kafka-topics`), and `register_schemas.sh` registers the Avro schema `manifest_event.avsc` under the subject `skyhigh.manifest.events.v1-value` in a Schema Registry via curl. This module is isolated in the dependency graph and functions as a standalone setup/tooling directory.

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`

## Collaborators

- `Kafka broker (kafka-topics CLI)`
- `Schema Registry HTTP API`
- `manifest_event.avsc`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates a Kafka topic named 'skyhigh.manifest.events.v1' with specific configur… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema definition (manifest_event.avsc) into a Schema Registr… | — |

---

See also: [Modules index](index.md) — every module in this run.
