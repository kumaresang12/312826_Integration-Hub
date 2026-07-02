# Module — `spikes/HUB-004/schemas`

_Domain hint: `Event-driven workflow/journey orchestration schema contracts`_

## Responsibility

Provides Avro schema definitions for event records used in the HUB-004 spike, including `JourneyEvent` for journey-level events, `StepEvent` for step-level workflow events, and a unified `ManifestEvent` that consolidates both journey and step events with shared correlation tracking and extensible payloads. This module is isolated with no code-level dependencies, serving purely as a schema contract layer for event serialization.

## Public surface

- `JourneyEvent`
- `StepEvent`
- `ManifestEvent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for a JourneyEvent record type that captures journey-related events with m… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for ManifestEvent records that support both journey-level and step-level e… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for a StepEvent record type used to capture step-level events in a workflo… | `StepEvent` |

---

See also: [Modules index](index.md) — every module in this run.
