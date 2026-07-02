# Module — `spikes/HUB-003/schemas` (LLD)

The `spikes/HUB-003/schemas` module holds five JSON Schema artifacts that validate journey manifests for the HUB-003 orchestration spike. It establishes `journey.base.schema.json` as the foundational contract—defining required fields, step structures, and common properties—then layers four specialized schemas atop it: `journey.linear.schema.json` enforces task-only sequential execution, `journey.branching.schema.json` permits conditional entry points without loops, `journey.looping.schema.json` requires explicit loop configuration with mandatory entry steps, and `journey.hitl.schema.json` models workflows interleaving automated and human intervention phases. Each schema refines the base type through JSON Schema composition, constraining which step types and structural patterns a manifest may declare.

This module exhibits zero fan-in and zero fan-out, indicating that no other module in the analyzed graph imports these schemas or depends on validation logic they would enforce at runtime. The isolation suggests either that consuming code lies outside the current scope—perhaps in a spike harness or external tooling—or that the schemas exist purely as documentation and have not yet been wired into the system's validation pipeline. The public surface comprises all five `.schema.json` files, signaling that each is intended for direct reference by manifest authors or validation libraries.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `spikes/HUB-003/schemas`.

_Domain hint: `Workflow/journey orchestration manifest validation`_

## Responsibility

Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) that establishes foundational structure (required fields, step definitions, common properties) and four specialized schemas that extend it to enforce constraints for distinct journey execution patterns: linear (sequential task-only steps), branching (conditional entry, no loops), looping (loop configurations with required entry), and human-in-the-loop (mixing automated and human intervention steps). This module is isolated with no fan-in/fan-out in the current graph, serving as a standalone schema reference for manifest validation.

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
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines the base JSON schema for journey manifests in the HUB-003 spike, establishing the foundat… | `journey.base.schema.json` |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines the JSON schema for branching journey manifests, extending the base journey schema. It en… | `journey.branching.schema` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON schema for human-in-the-loop journey manifests. It extends a base journey schema t… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | Defines the JSON schema for linear journey manifests, extending the base journey schema to enforc… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON schema for looping journey manifests. It extends a base journey schema, making the… | `journey.looping.schema.json` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
