# Module — `spikes/HUB-004/schemas`

_Domain hint: `Event streaming / workflow event schemas (Avro contracts for journey and step tracking)`_

## Responsibility

Provides Avro schema definitions for events emitted in the HUB-004 spike, defining the on-the-wire contracts for JourneyEvent, StepEvent, and a unified ManifestEvent that can represent both journey- and step-level events with correlation identifiers and flexible payload fields. This module is isolated in the dependency graph and serves as a standalone schema registry artifact for downstream producers/consumers.

## Public surface

- `JourneyEvent`
- `StepEvent`
- `ManifestEvent`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for JourneyEvent records, capturing journey-related events with metadata i… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines a unified Avro schema for ManifestEvent records that can represent both journey-level and… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for StepEvent records, capturing event metadata (event_type, timestamp, co… | `StepEvent` |

---

See also: [Modules index](index.md) — every module in this run.
