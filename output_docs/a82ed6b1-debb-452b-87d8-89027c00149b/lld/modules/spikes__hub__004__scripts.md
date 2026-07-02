# Module — `spikes/HUB-004/scripts` (LLD)

The `spikes/HUB-004/scripts` module carries operational responsibility for provisioning the Kafka and Schema Registry infrastructure that underpins the manifest-events pipeline in the HUB-004 spike. It exports two shell scripts—`create_topics.sh` and `register_schemas.sh`—that together bootstrap the `skyhigh.manifest.events.v1` topic with partition and retention policies, then register the `manifest_event.avsc` Avro schema under the appropriate `-value` subject in the Confluent Schema Registry. This module exhibits zero fan-in and zero fan-out, positioning it as a leaf module that depends on no internal collaborators and is depended upon by none; the sole side-effect surface consists of REST API calls to the Schema Registry and invocations of the `kafka-topics` CLI against the broker.

Because this module sits entirely outside the codebase's module dependency graph, it functions as a one-shot setup utility rather than a runtime component. The public surface includes the two shell entry points (`run_create`, `run_list`) and the topic name constant, but no programmatic interface is exposed to other modules—operational engineers invoke these scripts directly when standing up a spike environment. This isolation simplifies the deployment contract but also signals that schema evolution and topic lifecycle changes must be driven manually; automated drift detection or declarative reconciliation would require introducing a composition root that pulls these scripts into the module graph.

For a complete enumeration of the shell scripts and schema artifacts inside this module, consult the **Codebase Guide** entry for `spikes/HUB-004/scripts`.

_Domain hint: `Kafka/event-streaming infrastructure provisioning for a manifest-events pipeline`_

## Responsibility

Provides operational shell scripts for bootstrapping the Kafka infrastructure used by the HUB-004 spike: creating the `skyhigh.manifest.events.v1` topic with the desired partition and retention configuration, and registering the corresponding Avro schema (`manifest_event.avsc`) with the Confluent Schema Registry under the `-value` subject. This module is isolated in the dependency graph and serves as a one-shot setup utility for the spike environment.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 5 symbol(s) |
| Collaborators | 3 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `create_topics.sh`
- `register_schemas.sh`
- `run_create`
- `run_list`
- `skyhigh.manifest.events.v1`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/scripts/create_topics.sh` | This shell script is responsible for creating a Kafka topic named 'skyhigh.manifest.events.v1' wi… | `run_create`, `run_list`, `skyhigh.manifest.events.v1` |
| `spikes/HUB-004/scripts/register_schemas.sh` | This shell script registers an Avro schema (manifest_event.avsc) with a Schema Registry by postin… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__scripts.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
