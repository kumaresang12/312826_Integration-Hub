# Module — `spikes/HUB-003/manifests`

_Domain hint: `workflow orchestration / journey manifest configuration`_

## Responsibility

Provides example journey manifest configurations (JSON) demonstrating four workflow orchestration patterns: linear sequential pipelines, branching based on conditions, human-in-the-loop approvals, and looping/retry logic. These manifests serve as reference specifications or fixtures for the HUB-003 spike, illustrating how workflows can be declaratively described. The module is isolated in the dependency graph, indicating it is standalone example/reference data rather than imported by other modules.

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

See also: [Modules index](index.md) — every module in this run.
