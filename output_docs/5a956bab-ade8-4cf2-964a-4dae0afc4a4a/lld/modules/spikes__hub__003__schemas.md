# Module — `spikes/HUB-003/schemas` (LLD)

The `spikes/HUB-003/schemas` module is a leaf module with zero fan-in and zero fan-out, serving as a pure declarative validation contract for Journey data structures in the HUB-003 spike. Its responsibility is schema-only: `journey.base.schema.json` anchors the core vocabulary—`Journey`, `JourneyType`, `JourneyStep`, `StepAction`, `StepCondition`—while four specialized schemas layer topology-specific constraints on top. A linear journey forbids branching and looping; a branching journey enforces step ordering and valid branch targets; a looping journey mandates an entry point; a human-in-the-loop journey restricts all steps to human interaction. Because this module exports only JSON Schema files and TypeScript type aliases derived from them, it couples to no other modules and incurs no side-effect surface.

The absence of code-level collaborators reflects the spike's exploratory posture: schema definitions stabilize first, and consumer modules will appear in later increments once the validation contract proves sufficient. The public surface lists all five `.schema.json` files alongside the five principal type names, signaling that both runtime validation (via a schema validator) and compile-time typing (via generated or hand-written TypeScript interfaces) are intended use cases. Architects evaluating this spike should note that the module's isolation makes it trivial to lift into production or discard without ripple effects, a deliberate trade-off that prioritizes iteration speed over early integration.

For the complete file inventory and individual schema purposes, consult the **Codebase Guide** entry for `spikes/HUB-003/schemas`.

_Domain hint: `User journey orchestration / workflow modeling`_

## Responsibility

Provides JSON Schema definitions for validating Journey data structures within the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining core Journey concepts—name, type, steps, actions, conditions, and metadata—along with four specialized schemas that extend the base to enforce topology-specific constraints: linear (no branching/looping), branching (step ordering and valid branch targets), looping (requires entry point), and human-in-the-loop (all steps must be human steps). This module is isolated with no code-level dependencies and serves purely as a declarative validation contract for journey configurations.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 10 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `journey.base.schema.json`
- `journey.linear.schema.json`
- `journey.branching.schema.json`
- `journey.looping.schema.json`
- `journey.hitl.schema.json`
- `Journey`
- `JourneyType`
- `JourneyStep`
- `StepAction`
- `StepCondition`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines a JSON Schema specification for validating Journey data structures. It specifies required… | `Journey`, `JourneyType`, `JourneyStep`, … (+2) |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines a JSON Schema for branching journeys that extends a base journey schema. It enforces bran… | `journey.branching.schema` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON Schema for human-in-the-loop (HITL) journeys, extending a base journey schema and… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | Defines a JSON Schema for linear journeys, which are sequential user journeys without branching l… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON Schema for looping journeys that extends a base journey schema and mandates an ent… | `journey.looping.schema.json` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
