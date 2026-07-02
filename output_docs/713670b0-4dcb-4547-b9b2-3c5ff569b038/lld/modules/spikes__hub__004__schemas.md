# Module — `spikes/HUB-004/schemas` (LLD)

The `spikes/HUB-004/schemas` module holds Avro schema definitions that establish serialization contracts for event records flowing through the HUB-004 spike's journey orchestration subsystem. Its public surface exports three schema specifications: `JourneyEvent` for journey-level lifecycle tracking, `StepEvent` for step execution observability, and `ManifestEvent` as a unified envelope encompassing both with extended correlation and metadata fields. These `.avsc` files define the wire format for distributed coordination primitives—correlation identifiers, lifecycle states, and observability payloads—without imposing any runtime code dependencies.

This module exhibits zero fan-in and zero fan-out, positioning it as a pure leaf schema layer with no collaborators in either direction. Producers and consumers of these event types will reference the schema files directly for serialization/deserialization contracts, but no implementation code within the codebase currently depends on or is depended upon by this module. The isolation reflects its role as a specification artifact rather than an executable component, though the absence of dependent modules suggests the spike may still be wiring up event publishers or subscribers that will eventually import these schemas.

For the complete file listing and per-file schema purposes within this module, consult the **Codebase Guide** entry for `spikes/HUB-004/schemas`.

_Domain hint: `Event-driven workflow/journey orchestration and observability`_

## Responsibility

Defines Avro schema specifications for event records used within the HUB-004 spike, providing serialization contracts for journey-level events (`JourneyEvent`), step-level execution events (`StepEvent`), and a unified `ManifestEvent` that encompasses both with extended observability payload fields. These schemas establish the data structure for correlation identifiers, lifecycle tracking, and metadata exchange across distributed journey/step coordination systems. The module is isolated with no code dependencies, serving as a standalone schema definition layer intended for consumption by producers and consumers of these event types.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyEvent`
- `StepEvent`
- `ManifestEvent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines the Avro schema specification for JourneyEvent records, which capture journey-level lifec… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for ManifestEvent records, providing a unified structure for both journey-… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for StepEvent records used to track step-level execution events. The schem… | `StepEvent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
