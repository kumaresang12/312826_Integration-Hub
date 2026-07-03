# Module — `spikes/HUB-004/schemas` (LLD)

The `spikes/HUB-004/schemas` module holds Avro schema contracts for event records in a journey orchestration spike, exporting three top-level schemas: `JourneyEvent`, `StepEvent`, and `ManifestEvent`. It carries the responsibility of defining serialization formats and field structures for correlated event tracking across a workflow system, functioning as a pure contract layer with no runtime logic. The module exhibits zero fan-in and zero fan-out—it has no collaborators and no dependent modules within the analysed codebase—signaling that it operates as a standalone artifact consumed outside the system boundary, likely by external schema registries, code generators, or producer/consumer applications that require compile-time type safety for event payloads.

The public surface exposes three schema names, each backed by a corresponding `.avsc` file: `journey_event.avsc` for journey-level events, `step_event.avsc` for step execution events, and `manifest_event.avsc` for a unified schema combining both journey and step data. This isolation implies the module is a leaf in terms of module dependencies but inverted—it provides contracts consumed externally rather than internally, making it a natural candidate for versioning discipline and backward-compatibility enforcement. The absence of internal dependents suggests the spike environment has not yet wired these schemas into code paths that would create typical fan-in pressure.

For the complete file inventory and line-level purposes within this module, consult the **Codebase Guide** entry for `spikes/HUB-004/schemas`.

_Domain hint: `Event-driven workflow / journey orchestration and tracking`_

## Responsibility

Defines Avro schema contracts for event records used in the HUB-004 spike, including journey-level events (`JourneyEvent`), step-level workflow events (`StepEvent`), and a unified `ManifestEvent` schema that combines both journey and step event data. These schemas establish the data structure and serialization format for correlated event tracking across a workflow/journey system. The module is isolated in the dependency graph, functioning as a standalone contract definition consumed externally (e.g., by producers/consumers or code generators).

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
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for JourneyEvent records, specifying the structure for journey-level event… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for ManifestEvent records that capture both journey-level and step-level e… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for StepEvent records, which capture workflow step execution events with m… | `StepEvent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
