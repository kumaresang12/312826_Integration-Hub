# Module — `spikes/HUB-004/schemas` (LLD)

The `spikes/HUB-004/schemas` module holds Avro schema definitions that establish on-the-wire contracts for event streaming in the HUB-004 spike, exporting three distinct event shapes: `JourneyEvent`, `StepEvent`, and `ManifestEvent`. This module sits at zero fan-in and zero fan-out, signaling that it serves as a standalone schema registry artifact—no other module in the analyzed codebase currently imports these definitions, and the schemas themselves carry no code dependencies. The isolation is intentional for a spike exploring workflow event contracts, though it also means that any downstream producer or consumer logic lives outside the current substrate or has not yet been wired into the module graph.

The public surface comprises the three `.avsc` files that define journey-level events, step-level events, and a unified manifest structure capable of representing both with correlation identifiers and flexible payload fields. Because Avro schemas are data declarations rather than executable code, the module exhibits no cyclic risk and imposes no side-effect surface. The lack of collaborators underscores that this is a leaf artifact in the dependency sense, even if semantically it anchors the event taxonomy for HUB-004's journey and step tracking concerns.

For the complete file listing and per-file purpose statements, consult the **Codebase Guide** entry for `spikes/HUB-004/schemas`.

_Domain hint: `Event streaming / workflow event schemas (Avro contracts for journey and step tracking)`_

## Responsibility

Provides Avro schema definitions for events emitted in the HUB-004 spike, defining the on-the-wire contracts for JourneyEvent, StepEvent, and a unified ManifestEvent that can represent both journey- and step-level events with correlation identifiers and flexible payload fields. This module is isolated in the dependency graph and serves as a standalone schema registry artifact for downstream producers/consumers.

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
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for JourneyEvent records, capturing journey-related events with metadata i… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines a unified Avro schema for ManifestEvent records that can represent both journey-level and… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for StepEvent records, capturing event metadata (event_type, timestamp, co… | `StepEvent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
