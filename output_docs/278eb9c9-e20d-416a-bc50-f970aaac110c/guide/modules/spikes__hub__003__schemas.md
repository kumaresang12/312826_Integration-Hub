# Module — `spikes/HUB-003/schemas`

_Domain hint: `Workflow/journey orchestration manifest validation`_

## Responsibility

Provides JSON Schema definitions for validating journey manifests in the HUB-003 spike. Contains a base schema (`journey.base.schema.json`) that establishes foundational structure (required fields, step definitions, common properties) and four specialized schemas that extend it to enforce constraints for distinct journey execution patterns: linear (sequential task-only steps), branching (conditional entry, no loops), looping (loop configurations with required entry), and human-in-the-loop (mixing automated and human intervention steps). This module is isolated with no fan-in/fan-out in the current graph, serving as a standalone schema reference for manifest validation.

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

See also: [Modules index](index.md) — every module in this run.
