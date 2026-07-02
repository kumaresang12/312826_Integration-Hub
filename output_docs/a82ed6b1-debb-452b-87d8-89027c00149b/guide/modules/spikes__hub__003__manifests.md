# Module — `spikes/HUB-003/manifests`

_Domain hint: `Workflow/journey orchestration manifests (spike prototype)`_

## Responsibility

Provides example journey manifest JSON configurations for the HUB-003 spike, illustrating different workflow orchestration patterns: linear sequential steps (`linear_example.json`), conditional branching on step results (`branching_example.json`), retry/looping logic for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These serve as reference fixtures or sample inputs for a journey/workflow engine prototype and are not imported by other modules in the graph.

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

See also: [Modules index](index.md) — every module in this run.
