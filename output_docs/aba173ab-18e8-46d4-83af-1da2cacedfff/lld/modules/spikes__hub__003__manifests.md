# Module — `spikes/HUB-003/manifests` (LLD)

The `spikes/HUB-003/manifests` module is a leaf module with zero fan-in and zero fan-out, holding four example JSON manifests that illustrate journey orchestration patterns for the HUB-003 spike prototype. Its public surface exposes `linear_example.json`, `branching_example.json`, `looping_example.json`, and `hitl_example.json`—each demonstrating a distinct workflow capability (sequential steps, conditional branching, retry loops, and human-in-the-loop approval gates respectively). Because no other module imports these files, they function as reference fixtures or sample input data for a workflow engine under development rather than runtime dependencies in the production graph.

The absence of collaborators signals that this module serves a documentation or testing role within the spike rather than participating in compile-time or runtime composition. Engineers evaluating the HUB-003 prototype can use these manifests as canonical examples of the journey DSL without risk of introducing coupling to the broader codebase. The four patterns cover the core orchestration primitives needed for agent-driven workflows, making this module a useful starting point for understanding the intended feature surface of the journey engine.

For the complete file listing and individual manifest purposes, see the **Codebase Guide** entry for `spikes/HUB-003/manifests`.

_Domain hint: `Workflow/journey orchestration manifests (spike prototype)`_

## Responsibility

Provides example journey manifest JSON configurations for the HUB-003 spike, illustrating different workflow orchestration patterns: linear sequential steps (`linear_example.json`), conditional branching on step results (`branching_example.json`), retry/looping logic for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These serve as reference fixtures or sample inputs for a journey/workflow engine prototype and are not imported by other modules in the graph.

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
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest that conditionally executes different workflow paths based o… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop journey manifest configuration that specifies a deployment workflow r… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest configuration that orchestrates a sequential workflow for gener… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest configuration that implements retry logic for flaky tests, att… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__manifests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
