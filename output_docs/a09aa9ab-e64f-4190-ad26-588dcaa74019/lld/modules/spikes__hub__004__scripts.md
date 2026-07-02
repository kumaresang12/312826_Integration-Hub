# Module — `spikes/HUB-004/scripts` (LLD)

The `spikes/HUB-004/scripts` module is a leaf provisioning utility with zero fan-in and zero fan-out, carrying responsibility for bootstrapping Kafka infrastructure in the Skyhigh hub spike. Its public surface consists of two executable shell scripts: `create_topics.sh` orchestrates Docker-exec calls to `kafka-topics` to establish the `skyhigh.manifest.events.v1` topic with three partitions and replication factor one, while `register_schemas.sh` flattens `manifest_event.avsc` with Python and registers it under the subject `skyhigh.manifest.events.v1-value` by POSTing JSON to the Schema Registry HTTP API. Neither script is imported by other modules, reflecting a deliberate boundary between operational provisioning and application logic.

Because this module has no dependency or dependent modules, it occupies an isolated position in the codebase graph—appropriate for one-off setup tasks but a signal that no runtime code paths depend on schema registration succeeding programmatically. Developers onboarding to the spike should treat these scripts as manual prerequisites rather than CI-integrated provisioning steps. The Codebase Guide entry for `spikes/HUB-004/scripts` enumerates both shell files and their inline commands.

_Domain hint: `Kafka/Schema Registry provisioning for manifest event streaming (Skyhigh hub spike)`_

## Responsibility

Provides operational shell scripts for bootstrapping the Kafka infrastructure used in the HUB-004 spike: `create_topics.sh` creates and verifies the `skyhigh.manifest.events.v1` topic (3 partitions, RF=1) via `kafka-topics` inside Docker, and `register_schemas.sh` registers the `manifest_event.avsc` Avro schema under the subject `skyhigh.manifest.events.v1-value` in the Schema Registry by flattening the schema with Python and POSTing it via curl. This module is isolated in the dependency graph and serves as a standalone setup/provisioning utility.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `create_topics.sh`
- `register_schemas.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates a Kafka topic named 'skyhigh.manifest.events.v1' with 3 partitions and… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema (manifest_event.avsc) into a Schema Registry by first… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
