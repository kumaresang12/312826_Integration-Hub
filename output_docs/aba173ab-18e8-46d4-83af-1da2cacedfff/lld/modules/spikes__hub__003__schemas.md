# Module — `spikes/HUB-003/schemas` (LLD)

The `spikes/HUB-003/schemas` module establishes a contract layer for validating journey manifest files across five distinct topology patterns. With zero fan-in and zero fan-out, this is a pure leaf module in the dependency graph—its entire public surface consists of the five JSON Schema files themselves (`journey.base.schema.json` and four topology-specific extensions), which external validation tooling consumes directly rather than through code imports. The base schema defines shared manifest structure and step vocabulary, while `journey.linear.schema.json`, `journey.branching.schema.json`, `journey.looping.schema.json`, and `journey.hitl.schema.json` layer topology-specific constraints on top, enforcing required entry points, disallowing loops in linear flows, and introducing the `human` step kind for HITL journeys.

Because this module has no collaborators and no dependent modules, it functions as a standalone schema contract repository—validation logic in other modules will reference these schemas by path or URI, but the module itself imports nothing and exports no executable code. This isolation simplifies schema evolution (changes ripple only through validation call sites) but also means discoverability depends entirely on documentation and naming conventions. The schema files are co-located in `spikes/HUB-003/schemas` rather than embedded within a TypeScript module, signaling that they serve as external contracts rather than runtime data structures.

For the complete file manifest and individual schema purposes, consult the **Codebase Guide** entry for `spikes/HUB-003/schemas`.

_Domain hint: `Workflow / journey orchestration manifest validation`_

## Responsibility

Provides JSON Schema definitions for validating journey manifest files across multiple journey topologies. A single base schema (`journey.base.schema.json`) establishes shared step and manifest structure, and four specialized schemas extend it to enforce topology-specific constraints: linear (task-only, no conditions/loops), branching (requires `entry`, disallows `loop`), looping (requires `entry`, permits loop configs), and human-in-the-loop (adds a `human` step kind with required human config). This module is isolated in the dependency graph and functions as a self-contained schema contract layer for journey manifest validation.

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
| `spikes/HUB-003/schemas/journey.base.schema.json` | Defines the base JSON schema for journey manifests, specifying required fields, step structure, a… | `journey.base.schema.json` |
| `spikes/HUB-003/schemas/journey.branching.schema.json` | Defines a JSON schema for branching journey manifests. It extends a base journey schema, requires… | `journey.branching.schema.json` |
| `spikes/HUB-003/schemas/journey.hitl.schema.json` | Defines a JSON schema for human-in-the-loop (HITL) journey manifests. It extends a base journey s… | `journey.hitl.schema.json` |
| `spikes/HUB-003/schemas/journey.linear.schema.json` | Defines a JSON schema for linear journey manifests that extend the base journey schema. This sche… | `journey.linear.schema.json` |
| `spikes/HUB-003/schemas/journey.looping.schema.json` | Defines a JSON schema for looping journey manifests that extends a base journey schema. It requir… | `journey.looping.schema.json` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__schemas.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
