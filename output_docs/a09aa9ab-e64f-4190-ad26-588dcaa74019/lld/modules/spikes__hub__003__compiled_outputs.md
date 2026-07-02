# Module — `spikes/HUB-003/compiled_outputs` (LLD)

The `spikes/HUB-003/compiled_outputs` directory holds three JSON artifacts produced by spike experiments exploring branching workflows and human-in-the-loop integration: `branching_compiled.json`, `compiled.json`, and `compiled_hitl.json`. This module exhibits zero fan-in and zero fan-out—it contains no executable code and no other module consumes or produces these files through declared dependencies. The public surface consists solely of the three JSON files themselves, marking this as a pure data sink for ephemeral prototype output rather than a component in the runtime architecture.

The isolation is intentional for spike work: these artifacts capture experimental state for offline inspection without coupling the spike's scaffolding to production modules. A reader navigating dependency graphs will find no edges leading here, which simplifies cleanup when the spike concludes but also means automated tooling cannot verify whether these files remain in active use. The presence of both a general `compiled.json` and variant outputs (`branching_compiled.json`, `compiled_hitl.json`) suggests the spike iterated on workflow topology, though the substrates themselves live elsewhere in the `spikes/HUB-003` tree.

For the file-level detail and content fingerprints of each JSON artifact, consult the **Codebase Guide** entry for `spikes/HUB-003/compiled_outputs`, which enumerates all three outputs and their stated purposes.

_Domain hint: `Spike/prototype output artifacts for a hub feature (HUB-003), likely involving branching workflows and human-in-the-loop processes`_

## Responsibility

Holds compiled JSON output artifacts for the HUB-003 spike, including general compiled results (`compiled.json`), branching-flow output (`branching_compiled.json`), and human-in-the-loop workflow output (`compiled_hitl.json`). This module is isolated in the dependency graph — it contains no code and is consumed neither by nor from other modules; it serves purely as a storage location for spike experiment output data.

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
| `spikes/HUB-003/compiled_outputs/branching_compiled.json` | This file serves as a compiled output artifact for the HUB-003 spike, specifically containing bra… | — |
| `spikes/HUB-003/compiled_outputs/compiled.json` | This file appears to be an empty or placeholder compiled output file, likely intended to store JS… | — |
| `spikes/HUB-003/compiled_outputs/compiled_hitl.json` | This file is a compiled output artifact containing aggregated or processed data for the HUB-003 s… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__compiled_outputs.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
