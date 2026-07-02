# Module — `spikes/HUB-003/manifests`

_Domain hint: `workflow/journey orchestration manifests (CI/CD pipeline configuration)`_

## Responsibility

Provides example journey manifest JSON configurations for the HUB-003 spike, demonstrating four canonical workflow orchestration patterns: linear sequential pipelines (`linear_example.json`), conditional branching on success/failure (`branching_example.json`), retry loops for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These manifests serve as reference/fixture data describing declarative pipeline steps for code generation, testing, packaging, deployment, notifications, and manual approvals. The module is isolated in the dependency graph, indicating these are standalone configuration samples not directly imported by other code.

## Public surface

- `linear_example.json`
- `branching_example.json`
- `looping_example.json`
- `hitl_example.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest configuration that orchestrates a test execution workflow. O… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop workflow manifest that requires manual approval before deploying to p… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest that specifies a sequential workflow for code generation, test… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest configuration for retrying flaky tests. The manifest specifies… | — |

---

See also: [Modules index](index.md) — every module in this run.
