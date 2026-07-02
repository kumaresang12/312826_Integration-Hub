# Module — `spikes/HUB-004/scripts` (LLD)

The `spikes/HUB-004/scripts` module carries responsibility for Kafka infrastructure provisioning within the HUB-004 spike, exposing four shell-based entry points: `create_topics.sh` and `register_schemas.sh` as the primary scripts, plus `run_create` and `run_list` wrapper commands. Both scripts orchestrate external tooling—`create_topics.sh` invokes the Dockerized `kafka-topics.sh` CLI to configure the `skyhigh.manifest.events.v1` topic with explicit partitioning, replication, and retention parameters, while `register_schemas.sh` registers the `manifest_event.avsc` Avro schema against the Schema Registry's REST API under the `skyhigh.manifest.events.v1-value` subject. These collaborators (Docker, Kafka CLI, Schema Registry, and the Avro schema file) form the external surface the module coordinates, but no internal system module depends on or is depended upon by this directory.

With zero fan-in and zero fan-out, this module sits entirely outside the codebase's dependency graph—it functions as standalone operational tooling for spike setup, not as a library consumed by application code. The isolation is intentional: provisioning scripts are ephemeral infrastructure glue, invoked manually or via CI to prepare the Kafka environment before runtime components start. The lack of dependents confirms that the event pipeline's runtime logic lives elsewhere, likely consuming the topics and schemas this module provisions but never importing these shell scripts directly.

For the full file inventory and detailed purpose annotations within this module, see the Codebase Guide entry for `spikes/HUB-004/scripts`.

_Domain hint: `Kafka/event-streaming infrastructure provisioning for a manifest-events pipeline (Skyhigh hub spike)`_

## Responsibility

Provides shell-based provisioning scripts for the HUB-004 spike's Kafka infrastructure, handling the creation and configuration of the `skyhigh.manifest.events.v1` topic (with defined partitioning, replication, and retention) via Dockerized `kafka-topics.sh`, and registering the corresponding Avro schema from `manifest_event.avsc` under the `skyhigh.manifest.events.v1-value` subject in the Schema Registry via its REST API. This module is isolated in the dependency graph, functioning as standalone operational tooling for spike setup.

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
| `spikes/HUB-004/scripts/create_topics.sh` | This shell script creates and configures a Kafka topic named 'skyhigh.manifest.events.v1' with sp… | `run_create`, `run_list` |
| `spikes/HUB-004/scripts/register_schemas.sh` | Shell script that registers an Avro schema from the manifest_event.avsc file to the Schema Regist… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
