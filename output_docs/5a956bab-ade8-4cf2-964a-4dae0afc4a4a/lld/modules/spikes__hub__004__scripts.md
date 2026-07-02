# Module — `spikes/HUB-004/scripts` (LLD)

The `spikes/HUB-004/scripts` module sits outside the runtime dependency graph entirely, serving as a leaf module of operational tooling that provisions Kafka infrastructure for the HUB-004 spike. Its responsibility is bootstrapping: `create_topics.sh` uses a dockerized `kafka-topics` CLI to create the `skyhigh.manifest.events.v1` topic with three partitions and verify the result, while `register_schemas.sh` registers the corresponding Avro schema (`manifest_event.avsc`) against the Schema Registry under the subject `skyhigh.manifest.events.v1-value` via `curl`. With zero fan-in and zero fan-out, the module is a pure side-effect surface—no runtime code depends on it, and it depends on no other modules—making it safe to modify or remove without ripple effects through the codebase.

The public surface comprises the two shell scripts plus their exported entry points `run_create` and `run_list`, designed for manual or CI-driven invocation rather than programmatic import. Because this is spike infrastructure rather than production provisioning, the scripts assume local Docker access to the Kafka broker and Schema Registry, and they carry no error-recovery logic or idempotency guarantees. Readers seeking the complete file inventory and inline documentation should consult the **Codebase Guide** entry for `spikes/HUB-004/scripts`, which enumerates both scripts and their embedded usage instructions.

_Domain hint: `Event streaming infrastructure setup (Kafka topic and Avro schema provisioning for manifest events)`_

## Responsibility

Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike. `create_topics.sh` provisions the `skyhigh.manifest.events.v1` topic (3 partitions) via a dockerized `kafka-topics` CLI and lists topics for verification, while `register_schemas.sh` registers the corresponding Avro schema (`manifest_event.avsc`) under the subject `skyhigh.manifest.events.v1-value` against a Schema Registry via `curl`. The module is isolated in the dependency graph and functions as standalone setup tooling.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 4 symbol(s) |
| Collaborators | 4 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates a Kafka topic named 'skyhigh.manifest.events.v1' with 3 partitions and… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema (manifest_event.avsc) to a Schema Registry under the s… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
