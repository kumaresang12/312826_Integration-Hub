# Module — `spikes/HUB-004/schemas`

_Domain hint: `Event-driven workflow/journey orchestration and observability`_

## Responsibility

Defines Avro schema specifications for event records used within the HUB-004 spike, providing serialization contracts for journey-level events (`JourneyEvent`), step-level execution events (`StepEvent`), and a unified `ManifestEvent` that encompasses both with extended observability payload fields. These schemas establish the data structure for correlation identifiers, lifecycle tracking, and metadata exchange across distributed journey/step coordination systems. The module is isolated with no code dependencies, serving as a standalone schema definition layer intended for consumption by producers and consumers of these event types.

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

See also: [Modules index](index.md) — every module in this run.
