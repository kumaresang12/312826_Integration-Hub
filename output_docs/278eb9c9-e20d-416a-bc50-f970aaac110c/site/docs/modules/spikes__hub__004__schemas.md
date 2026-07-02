# Module — `spikes/HUB-004/schemas`

_Domain hint: `Workflow/journey event streaming and observability (Avro-based event schema contracts)`_

## Responsibility

Defines Avro schemas for event records used in the HUB-004 spike, covering journey-level (`JourneyEvent`), step-level (`StepEvent`), and a unified (`ManifestEvent`) event type that merges both into a single evolvable schema. These schemas standardize event structure — including identifiers, correlation IDs, timestamps, status, and payloads — to support serialization, observability, and tracing across distributed workflow components. The module is currently isolated in the dependency graph, indicating it serves as a standalone schema definition artifact intended for consumption by producers/consumers not yet wired in.

## Public surface

- `JourneyEvent`
- `StepEvent`
- `ManifestEvent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for JourneyEvent records, which capture journey-level events with metadata… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for ManifestEvent records that unifies journey and step event types into a… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for StepEvent records that capture step-level execution events with correl… | `StepEvent` |

---

See also: [Modules index](index.md) — every module in this run.
