# Module — `spikes/HUB-004/scripts` (LLD)

The `spikes/HUB-004/scripts` module carries responsibility for operational bootstrap of the Kafka infrastructure underlying the Skyhigh manifest events pipeline. Its public surface consists of two shell scripts—`create_topics.sh` and `register_schemas.sh`—that provision the `skyhigh.manifest.events.v1` topic and register the corresponding Avro schema under subject `skyhigh.manifest.events.v1-value` with the Confluent Schema Registry. Both scripts are designed to run once before any producers or consumers start, making this a classic side-effect surface with zero fan-in and zero fan-out; no other modules depend on it at the code level, and it depends on no application modules in return.

The module's collaborators are purely external: the Kafka broker (invoked via `kafka-topics` CLI), the Confluent Schema Registry HTTP API, and the `manifest_event.avsc` schema artifact. This isolation reflects the spike's operational hygiene—infrastructure setup is cleanly separated from business logic—but also signals that the scripts must be invoked manually or orchestrated by deployment tooling. The lack of dependent modules means nothing in the codebase will fail at compile time if the topic or schema is missing; failures surface only at runtime when producers attempt to publish.

For a complete file listing and deeper per-file purpose statements, see the Codebase Guide entry for `spikes/HUB-004/scripts`.

_Domain hint: `Event streaming / Kafka infrastructure provisioning for the Skyhigh manifest events pipeline`_

## Responsibility

Provides operational bootstrap shell scripts for the HUB-004 spike's Kafka infrastructure, handling one-time setup tasks: creating the `skyhigh.manifest.events.v1` Kafka topic (with 3 partitions, supporting both Dockerized and local Kafka via `kafka-topics.sh`/`kafka-topics`) and registering the corresponding Avro schema (`manifest_event.avsc`) under subject `skyhigh.manifest.events.v1-value` with the Confluent Schema Registry over HTTP. This module is isolated with no code-level collaborators; it is intended to be invoked manually or by deployment tooling to prepare the messaging substrate before producers/consumers run.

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
- `skyhigh.manifest.events.v1`
- `skyhigh.manifest.events.v1-value`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | Shell script that creates and lists a Kafka topic named 'skyhigh.manifest.events.v1' with 3 parti… | `run_create`, `run_list`, `skyhigh.manifest.events.v1` |
| `spikes/HUB-004/scripts/register_schemas.sh` | Bash script that registers an Avro schema (manifest_event.avsc) with a Schema Registry service un… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
