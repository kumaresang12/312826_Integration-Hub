# Module — `spikes/HUB-004/schemas` (LLD)

The `spikes/HUB-004/schemas` module carries responsibility for defining Avro event schema contracts that standardize structure for workflow observability and streaming. It exports three schemas—`JourneyEvent`, `StepEvent`, and `ManifestEvent`—each formalizing identifiers, correlation IDs, timestamps, status enumerations, and nested payloads to ensure consistent serialization across distributed components. The unified `ManifestEvent` schema merges journey and step semantics into a single evolvable record type, reducing schema proliferation while preserving type safety for consumers that need both event classes.

Both fan-in and fan-out are zero: no module in the codebase currently depends on these schemas, and the schemas themselves declare no outbound dependencies. This isolation is typical for a spike artifact awaiting integration—producers and consumers that will serialize or deserialize `journey_event.avsc`, `step_event.avsc`, and `manifest_event.avsc` have not yet been wired into the dependency graph. Readers evaluating this module should recognize it as a standalone contract definition, likely shared out-of-band (via schema registry or generated code) rather than imported directly by application modules.

For the complete file manifest and individual schema purposes, consult the **Codebase Guide** entry for `spikes/HUB-004/schemas`, which enumerates all three `.avsc` files and their specific event semantics.

_Domain hint: `Workflow/journey event streaming and observability (Avro-based event schema contracts)`_

## Responsibility

Defines Avro schemas for event records used in the HUB-004 spike, covering journey-level (`JourneyEvent`), step-level (`StepEvent`), and a unified (`ManifestEvent`) event type that merges both into a single evolvable schema. These schemas standardize event structure — including identifiers, correlation IDs, timestamps, status, and payloads — to support serialization, observability, and tracing across distributed workflow components. The module is currently isolated in the dependency graph, indicating it serves as a standalone schema definition artifact intended for consumption by producers/consumers not yet wired in.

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
| `spikes/HUB-004/schemas/journey_event.avsc` | Defines an Avro schema for JourneyEvent records, which capture journey-level events with metadata… | `JourneyEvent` |
| `spikes/HUB-004/schemas/manifest_event.avsc` | Defines an Avro schema for ManifestEvent records that unifies journey and step event types into a… | `ManifestEvent` |
| `spikes/HUB-004/schemas/step_event.avsc` | Defines an Avro schema for StepEvent records that capture step-level execution events with correl… | `StepEvent` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__004__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
