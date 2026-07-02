# Module — `spikes/HUB-003/schemas`

_Domain hint: `User journey orchestration / workflow modeling`_

## Responsibility

Provides JSON Schema definitions for validating Journey data structures within the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining core Journey concepts—name, type, steps, actions, conditions, and metadata—along with four specialized schemas that extend the base to enforce topology-specific constraints: linear (no branching/looping), branching (step ordering and valid branch targets), looping (requires entry point), and human-in-the-loop (all steps must be human steps). This module is isolated with no code-level dependencies and serves purely as a declarative validation contract for journey configurations.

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

See also: [Modules index](index.md) — every module in this run.
