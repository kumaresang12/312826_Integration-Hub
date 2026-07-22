# Module — `spikes/HUB-004/scripts` (LLD)

The `spikes/HUB-004/scripts` module serves as the operational bootstrap layer for the HUB-004 spike's Kafka infrastructure, exposing four shell entry points (`create_topics.sh`, `register_schemas.sh`, `run_create`, `run_list`) that provision the `skyhigh.manifest.events.v1` topic and register the corresponding Avro schema (`manifest_event.avsc`) into Schema Registry. With zero fan-in and zero fan-out, this module is a true leaf in the dependency graph—it collaborates exclusively with external systems (Kafka broker via `kafka-topics` CLI, Schema Registry HTTP API) rather than other modules in the codebase. The public surface comprises bash scripts that wrap `docker exec` or direct CLI invocations, making the provisioning workflow repeatable without requiring internal language bindings or shared libraries.

Because this directory sits under `spikes/`, it functions as throwaway tooling for a proof-of-concept rather than production infrastructure; its isolation ensures that experimental Kafka setup does not couple to core application modules. The absence of dependent modules confirms that no application code relies on these scripts programmatically—they exist solely for manual or CI-driven environment setup. For the complete file manifest and implementation details of `create_topics.sh` and `register_schemas.sh`, consult the Codebase Guide entry for this module.

_Domain hint: `Event streaming / Kafka infrastructure provisioning for a manifest-events pipeline`_

## Responsibility

Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure: `create_topics.sh` creates and lists the `skyhigh.manifest.events.v1` Kafka topic (via `docker exec` or local `kafka-topics`), and `register_schemas.sh` registers the Avro schema `manifest_event.avsc` under the subject `skyhigh.manifest.events.v1-value` in a Schema Registry via curl. This module is isolated in the dependency graph and functions as a standalone setup/tooling directory.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 4 symbol(s) |
| Collaborators | 3 |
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
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates a Kafka topic named 'skyhigh.manifest.events.v1' with specific configur… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema definition (manifest_event.avsc) into a Schema Registr… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
