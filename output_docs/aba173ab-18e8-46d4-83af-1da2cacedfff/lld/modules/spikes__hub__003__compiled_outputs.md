# Module — `spikes/HUB-003/compiled_outputs` (LLD)

The `spikes/HUB-003/compiled_outputs` directory holds serialized JSON artifacts from spike experimentation, functioning as a pure data module with zero fan-in and zero fan-out. Its responsibility is to store three compiled workflow outputs: `branching_compiled.json` (a branching conversation scenario), `compiled.json` (a general compiled result), and `compiled_hitl.json` (a Human-In-The-Loop flow artifact). No modules depend on this directory, and it imports nothing, placing it at the periphery of the dependency graph as a leaf node that exists solely for developer inspection or historical reference during spike development.

Because this module exposes no executable symbols and maintains no collaborators, it represents an archival boundary rather than an active component in the runtime system. The public surface consists entirely of JSON files, which cannot be statically analyzed for coupling or invoked by other modules, making this directory invisible to the production dependency graph. Readers seeking behavioral or integration context will find none here; the files document experimental outcomes rather than provide reusable abstractions.

For a complete file listing and individual artifact summaries within `spikes/HUB-003/compiled_outputs`, refer to the corresponding Codebase Guide entry for this module.

_Domain hint: `Spike experimentation artifacts / compiled workflow outputs (HITL and branching flows)`_

## Responsibility

Stores compiled JSON output artifacts produced by the HUB-003 spike, including a branching flow definition (`branching_compiled.json`), a general compiled output (`compiled.json`), and a Human-In-The-Loop compiled result (`compiled_hitl.json`). This module is isolated with no code dependencies — it serves purely as a data/artifact directory holding serialized results from spike experimentation.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `branching_compiled.json`
- `compiled.json`
- `compiled_hitl.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/compiled_outputs/branching_compiled.json` | This file is a compiled JSON output representing a branching scenario or conversational flow stru… | — |
| `spikes/HUB-003/compiled_outputs/compiled.json` | This file contains no code or declarations. It is an empty or placeholder JSON file within the co… | — |
| `spikes/HUB-003/compiled_outputs/compiled_hitl.json` | This is an empty or data-only JSON file with no executable code. It appears to be a compiled outp… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiled_outputs.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
