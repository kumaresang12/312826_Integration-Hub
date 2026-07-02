# Module — `spikes/HUB-003/schemas`

_Domain hint: `Workflow / journey orchestration schema definitions`_

## Responsibility

Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Establishes a base schema (`journey.base.schema.json`) defining core structure — steps, entry points, and journey types — and derives four specialized variants: linear (task-only, no conditionals), branching (conditional transitions, no loops), looping (with loop configurations), and human-in-the-loop (requiring role and approvalType on human steps). This module is isolated with no graph-level collaborators, serving as standalone contract definitions consumable by validators or manifest authors.

## Public surface

- `journey.base.schema.json`
- `journey.branching.schema.json`
- `journey.hitl.schema.json`
- `journey.linear.schema.json`
- `journey.looping.schema.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines the base JSON schema for journey manifests, specifying required fields, step definitions,… | `journey.base.schema.json` |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines a JSON schema for branching journey configurations. It extends a base journey schema, req… | `journey.branching.schema.json` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON schema for human-in-the-loop (HITL) journeys by extending the base journey schema.… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | This JSON schema file extends a base journey schema to define linear journeys, which are restrict… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON schema for looping journeys by extending the base journey schema. It specifies tha… | `journey.looping.schema.json` |

---

See also: [Modules index](index.md) — every module in this run.
