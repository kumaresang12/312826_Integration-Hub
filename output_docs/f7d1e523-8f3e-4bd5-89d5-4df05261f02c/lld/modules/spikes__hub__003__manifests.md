# Module — `spikes/HUB-003/manifests` (LLD)

The `spikes/HUB-003/manifests` module holds four JSON files that serve as reference specifications for workflow orchestration patterns explored in the HUB-003 spike: `linear_example.json` demonstrates sequential pipelines, `branching_example.json` shows conditional routing, `hitl_example.json` illustrates human-in-the-loop approval gates, and `looping_example.json` defines retry logic for flaky operations. With zero fan-in and zero fan-out, this module is a leaf in the dependency graph—no other modules import these manifests, positioning them as standalone fixtures or documentation artifacts rather than runtime dependencies.

The public surface exposes all four JSON files directly, suggesting these manifests are intended for manual inspection, testing harnesses, or as templates to be copied and adapted. The isolation in the dependency graph means changes here carry no ripple risk to other modules, though it also implies the spike may not yet have wired these manifests into a workflow engine or orchestrator. Readers evaluating the spike's architectural direction should note whether the absence of collaborators reflects an incomplete integration or a deliberate choice to keep example data decoupled during early exploration.

For the complete file listing and individual manifest purposes, consult the Codebase Guide entry for `spikes/HUB-003/manifests`.

_Domain hint: `workflow orchestration / journey manifest configuration`_

## Responsibility

Provides example journey manifest configurations (JSON) demonstrating four workflow orchestration patterns: linear sequential pipelines, branching based on conditions, human-in-the-loop approvals, and looping/retry logic. These manifests serve as reference specifications or fixtures for the HUB-003 spike, illustrating how workflows can be declaratively described. The module is isolated in the dependency graph, indicating it is standalone example/reference data rather than imported by other modules.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest configuration that routes workflow execution based on test r… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop journey manifest configuration that requires manual approval before p… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest that specifies a sequential code build pipeline consisting of c… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest configuration for retrying flaky tests. Specifies a maximum it… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__manifests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
