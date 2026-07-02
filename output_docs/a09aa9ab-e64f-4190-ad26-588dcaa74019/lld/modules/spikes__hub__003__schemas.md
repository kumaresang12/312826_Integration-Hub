# Module — `spikes/HUB-003/schemas` (LLD)

The `spikes/HUB-003/schemas` module provides a set of JSON Schema definitions that establish the validation contract for journey configuration files within the HUB-003 spike, covering four distinct topologies: linear, branching, looping, and human-in-the-loop. `journey.base.schema.json` defines the foundational structure—journey id, name, version, type, and steps with task, condition, loop, and human semantics—while the four specialized schemas (`journey.linear.schema.json`, `journey.branching.schema.json`, `journey.looping.schema.json`, `journey.hitl.schema.json`) extend the base to enforce topology-specific constraints such as conditional logic restrictions in branching journeys or role and approval metadata in HITL flows.

With zero fan-in and zero fan-out, this module is a leaf in the dependency graph, indicating its role as a purely declarative artifact rather than an active runtime component. No other module references these schemas programmatically, suggesting they serve configuration tooling, external validators, or documentation consumers outside the codebase's call graph. The public surface exposes all five schema files directly, treating each as a self-contained validation boundary without internal helper structures.

For the complete file listing and per-file purpose statements, consult the Codebase Guide entry for `spikes/HUB-003/schemas`.

_Domain hint: `Workflow/journey orchestration schema definitions`_

## Responsibility

Provides JSON Schema definitions for validating journey configuration files in the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) defining the core journey structure — id, name, version, type, steps with task/condition/loop/human semantics — plus four specialized schemas that extend the base for specific journey topologies: `linear` (task-only sequential), `branching` (conditional, no loops), `looping` (iterative with loop configs), and `hitl` (human-in-the-loop with role and approvalType). This module is isolated in the dependency graph and serves purely as a declarative validation contract for journey definitions.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 5 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
