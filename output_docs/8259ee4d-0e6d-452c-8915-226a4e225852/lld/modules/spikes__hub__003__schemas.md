# Module — `spikes/HUB-003/schemas` (LLD)

The `spikes/HUB-003/schemas` module carries sole responsibility for defining the JSON Schema contract vocabulary that governs journey manifest validation across the HUB-003 spike. It establishes `journey.base.schema.json` as the foundational schema—specifying core properties like `id`, `name`, `version`, and the `steps` array with its step-type and configuration constraints—then layers four topology-specific extensions atop it: `journey.linear.schema.json` constrains flows to sequential task-only execution, `journey.branching.schema.json` enforces an entry-point requirement while prohibiting loops, `journey.looping.schema.json` permits iterative loop configurations, and `journey.hitl.schema.json` demands `role` and `approvalType` fields for human-in-the-loop steps. All five schemas constitute the module's public surface; no other module depends on it, and it declares zero outbound dependencies.

This zero fan-in, zero fan-out topology signals a self-contained schema contract library operating in isolation—typical for spike-phase exploration where runtime validation machinery may not yet exist. The absence of code-level collaborators means these schemas likely serve external tooling (linters, test fixtures, documentation generators) or await integration into a validation layer that has yet to land in the codebase. No files show degradation, and the module exposes no executable symbols, only declarative schema artifacts.

For the complete file manifest and individual schema purposes within `spikes/HUB-003/schemas`, consult the Codebase Guide entry for this module.

_Domain hint: `Workflow/journey orchestration schema validation`_

## Responsibility

Provides JSON Schema definitions for journey manifests in the HUB-003 spike, establishing a base schema (`journey.base.schema.json`) that defines core journey structure (id, name, version, steps with type/config validation) and four specialized variants that extend it: linear (sequential task-only flows), branching (entry-point required, no loops), looping (supports iterative loop configurations), and HITL (human-in-the-loop steps requiring role and approvalType). This module is isolated with no code-level dependencies, serving as a self-contained schema contract library for validating different journey topology types.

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
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines a JSON schema for the base journey structure in the HUB-003 spike. It specifies required… | `journey.base.schema.json` |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines a JSON schema for branching journey structures that extend a base journey schema. Enforce… | `journey.branching.schema.json` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON schema for human-in-the-loop (HITL) journeys, extending a base journey schema. It… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | Defines a JSON schema that specifies the structure of linear journeys, which are restricted to se… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON schema for looping journeys that extends the base journey schema. It requires an e… | `journey.looping.schema.json` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
