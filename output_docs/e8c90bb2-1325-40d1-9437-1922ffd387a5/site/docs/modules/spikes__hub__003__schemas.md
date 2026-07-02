# Module — `spikes/HUB-003/schemas`

_Domain hint: `Workflow/journey orchestration schema validation`_

## Responsibility

Provides JSON Schema definitions for journey manifests in the HUB-003 spike, establishing a base schema (`journey.base.schema.json`) that defines core journey structure (id, name, version, steps with type/config validation) and four specialized variants that extend it: linear (sequential task-only flows), branching (entry-point required, no loops), looping (supports iterative loop configurations), and HITL (human-in-the-loop steps requiring role and approvalType). This module is isolated with no code-level dependencies, serving as a self-contained schema contract library for validating different journey topology types.

## Public surface

- `journey.base.schema.json`
- `journey.linear.schema.json`
- `journey.branching.schema.json`
- `journey.looping.schema.json`
- `journey.hitl.schema.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines a JSON schema for the base journey structure in the HUB-003 spike. It specifies required… | `journey.base.schema.json` |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines a JSON schema for branching journey structures that extend a base journey schema. Enforce… | `journey.branching.schema.json` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON schema for human-in-the-loop (HITL) journeys, extending a base journey schema. It… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | Defines a JSON schema that specifies the structure of linear journeys, which are restricted to se… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON schema for looping journeys that extends the base journey schema. It requires an e… | `journey.looping.schema.json` |

---

See also: [Modules index](index.md) — every module in this run.
