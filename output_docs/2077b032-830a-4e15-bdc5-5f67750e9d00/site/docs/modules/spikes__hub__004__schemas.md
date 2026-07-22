# Module — `spikes/HUB-004/schemas`

_Domain hint: `Event-driven workflow / journey orchestration and tracking`_

## Responsibility

Defines Avro schema contracts for event records used in the HUB-004 spike, including journey-level events (`JourneyEvent`), step-level workflow events (`StepEvent`), and a unified `ManifestEvent` schema that combines both journey and step event data. These schemas establish the data structure and serialization format for correlated event tracking across a workflow/journey system. The module is isolated in the dependency graph, functioning as a standalone contract definition consumed externally (e.g., by producers/consumers or code generators).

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

See also: [Modules index](index.md) — every module in this run.
