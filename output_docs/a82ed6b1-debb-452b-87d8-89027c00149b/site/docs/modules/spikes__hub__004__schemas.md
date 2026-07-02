# Module — `spikes/HUB-004/schemas`

_Domain hint: `workflow/journey event tracking and observability (event-driven pipeline instrumentation)`_

## Responsibility

Defines Avro schemas for event contracts used in a workflow/journey tracking system. Provides three record types: `JourneyEvent` for journey-level events, `StepEvent` for step-level execution events with tracing metadata, and `ManifestEvent` as a unified schema encompassing both journey and step event fields. These schemas serve as the wire-format contracts for event serialization and distributed observability. The module is isolated in the dependency graph, suggesting it functions as a standalone schema definition artifact consumed by external producers/consumers (likely via Avro tooling or a schema registry) rather than being imported by other code in this spike.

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

See also: [Modules index](index.md) — every module in this run.
