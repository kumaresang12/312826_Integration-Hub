# Module — `spikes/HUB-003/schemas` (LLD)

The `spikes/HUB-003/schemas` module holds JSON Schema definitions that establish validation contracts for journey manifests within the HUB-003 spike. It publishes five schema files: a foundational `journey.base.schema.json` that defines core structure—steps, entry points, and journey types—plus four specialized variants (`journey.linear.schema.json`, `journey.branching.schema.json`, `journey.looping.schema.json`, and `journey.hitl.schema.json`) that layer constraints appropriate to each orchestration pattern. Linear journeys permit only task steps with no conditionals, branching journeys allow conditional transitions but prohibit loops, looping journeys introduce loop configurations, and human-in-the-loop journeys require `role` and `approvalType` fields on human steps.

This module exhibits zero fan-in and zero fan-out at the graph level, meaning no code collaborators depend on these schemas programmatically within the analyzed codebase. The isolation reflects its role as a pure contract artifact: these schemas serve validators, manifest authors, or external tooling rather than other modules in the system. The public surface consists entirely of schema files, with no executable code or degraded artifacts, making the module a stable reference for anyone designing or validating journey configurations.

For the complete file inventory and individual schema purposes, consult the Codebase Guide entry for `spikes/HUB-003/schemas`.

_Domain hint: `Workflow / journey orchestration schema definitions`_

## Responsibility

Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Establishes a base schema (`journey.base.schema.json`) defining core structure — steps, entry points, and journey types — and derives four specialized variants: linear (task-only, no conditionals), branching (conditional transitions, no loops), looping (with loop configurations), and human-in-the-loop (requiring role and approvalType on human steps). This module is isolated with no graph-level collaborators, serving as standalone contract definitions consumable by validators or manifest authors.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
