# Module — `spikes/HUB-003/schemas`

_Domain hint: `Workflow/journey orchestration schema definitions`_

## Responsibility

Provides JSON Schema definitions for validating journey configuration files in the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining the core journey structure — id, name, version, type, steps with task/condition/loop/human semantics — plus four specialized schemas that extend the base for specific journey topologies: `linear` (task-only sequential), `branching` (conditional, no loops), `looping` (iterative with loop configs), and `hitl` (human-in-the-loop with role and approvalType). This module is isolated in the dependency graph and serves purely as a declarative validation contract for journey definitions.

## Public surface

- `journey.base.schema.json`
- `journey.linear.schema.json`
- `journey.branching.schema.json`
- `journey.looping.schema.json`
- `journey.hitl.schema.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines a JSON Schema for validating journey configuration files. It specifies the structure for… | `journey.base.schema.json` |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines a JSON Schema for branching journeys that extends the base journey schema. It enforces th… | `journey.branching.schema.json` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON Schema for human-in-the-loop (HITL) journeys by extending the base journey schema.… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | Defines a JSON Schema for linear journeys by extending the base journey schema. It enforces const… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON Schema for looping journeys, extending the base journey schema to require an 'entr… | `journey.looping.schema.json` |

---

See also: [Modules index](index.md) — every module in this run.
