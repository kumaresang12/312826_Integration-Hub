# Module — `spikes/HUB-004/schemas` (LLD)

The `spikes/HUB-004/schemas` module functions as a pure schema contract layer, defining three Avro event records—`JourneyEvent`, `StepEvent`, and `ManifestEvent`—that serve as serialization boundaries for the HUB-004 event-driven workflow spike. With zero fan-in and zero fan-out, this module exhibits the hallmark isolation of a leaf dependency: it declares data shapes but consumes no other modules and is not yet depended upon by any code in the codebase. The unified `ManifestEvent` schema consolidates both journey-level and step-level event structures with shared correlation tracking, suggesting an intent to provide a single envelope format for heterogeneous workflow events.

Because the module exposes only schema artifacts—`journey_event.avsc`, `step_event.avsc`, and `manifest_event.avsc`—rather than executable code, its public surface of three symbols reflects design-time contracts rather than runtime entry points. This isolation is typical for schema registries or contract-first architectures where producer and consumer implementations are developed separately. The absence of collaborators means downstream modules will need to parse or generate these events independently, maintaining a loose coupling through the schema layer alone.

For the complete file listing and per-file responsibility summaries within `spikes/HUB-004/schemas`, refer to the module's entry in the Codebase Guide.

_Domain hint: `Event-driven workflow/journey orchestration schema contracts`_

## Responsibility

Provides Avro schema definitions for event records used in the HUB-004 spike, including `JourneyEvent` for journey-level events, `StepEvent` for step-level workflow events, and a unified `ManifestEvent` that consolidates both journey and step events with shared correlation tracking and extensible payloads. This module is isolated with no code-level dependencies, serving purely as a schema contract layer for event serialization.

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
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for a JourneyEvent record type that captures journey-related events with m… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for ManifestEvent records that support both journey-level and step-level e… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for a StepEvent record type used to capture step-level events in a workflo… | `StepEvent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
