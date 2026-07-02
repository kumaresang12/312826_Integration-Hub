# Module — `spikes/HUB-003/manifests`

_Domain hint: `Workflow orchestration / journey manifest specification`_

## Responsibility

Provides example journey manifest configurations in JSON format for the HUB-003 spike, demonstrating four distinct workflow orchestration patterns: linear (sequential steps), branching (conditional paths), looping (retry logic), and human-in-the-loop (approval gates). These declarative manifests serve as reference specifications and test fixtures for a journey/workflow orchestration engine. The module is isolated in the dependency graph, functioning purely as static configuration data.

## Public surface

- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest configuration that orchestrates a test-then-conditionally-br… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop journey manifest configuration that specifies a deployment workflow r… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest configuration that specifies a sequential workflow for generati… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest configuration for retrying flaky tests up to 3 times, with not… | — |

---

See also: [Modules index](index.md) — every module in this run.
