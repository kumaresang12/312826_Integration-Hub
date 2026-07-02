# Module — `spikes/HUB-004/schemas` (LLD)

The `spikes/HUB-004/schemas` module serves as a standalone schema registry artifact, defining three Avro record types—`JourneyEvent`, `StepEvent`, and `ManifestEvent`—that establish the wire-format contracts for a workflow observability pipeline. With zero fan-in and zero fan-out, this module exhibits the hallmark isolation of a pure schema definition layer: no other module in the spike imports it, and it imports nothing in return. This decoupling is intentional; the schemas are consumed externally, likely by event producers and consumers via Avro serialization tooling or a centralized schema registry, rather than being referenced as code dependencies within the spike itself.

The public surface comprises exactly the three schema names, each corresponding to one `.avsc` file in the module. `JourneyEvent` captures journey-level lifecycle events, `StepEvent` instruments individual step executions with tracing metadata, and `ManifestEvent` provides a unified envelope that subsumes fields from both journey and step contexts. This tripartite design suggests a layered event taxonomy: coarse-grained journey telemetry, fine-grained step telemetry, and a composite schema that supports both dimensions in a single message type. The absence of dependent modules confirms that schema enforcement happens at serialization boundaries outside this codebase, not through compile-time imports.

For the full file listing and per-schema purposes, see the Codebase Guide entry for `spikes/HUB-004/schemas`.

_Domain hint: `workflow/journey event tracking and observability (event-driven pipeline instrumentation)`_

## Responsibility

Defines Avro schemas for event contracts used in a workflow/journey tracking system. Provides three record types: `JourneyEvent` for journey-level events, `StepEvent` for step-level execution events with tracing metadata, and `ManifestEvent` as a unified schema encompassing both journey and step event fields. These schemas serve as the wire-format contracts for event serialization and distributed observability. The module is isolated in the dependency graph, suggesting it functions as a standalone schema definition artifact consumed by external producers/consumers (likely via Avro tooling or a schema registry) rather than being imported by other code in this spike.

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
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for journey events, specifying the structure of JourneyEvent records inclu… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for the ManifestEvent record type, which captures both journey-level and s… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for step-level events in a workflow or pipeline system. The schema capture… | `StepEvent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
