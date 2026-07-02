# Module — `spikes/HUB-003/manifests`

_Domain hint: `Workflow/pipeline orchestration manifests (CI/CD journey definitions)`_

## Responsibility

Provides example JSON manifests demonstrating different journey workflow patterns for the HUB-003 spike: linear (sequential build/test/package), branching (conditional deploy vs. bug-ticket based on test results), looping (retry-with-max-attempts for flaky tests), and human-in-the-loop (manual approval before production deploy). These serve as reference or fixture configurations for a journey/pipeline execution engine. The module is isolated in the dependency graph — no code imports from or is imported by it, consistent with it being static manifest data.

## Public surface

- `branching_example.json`
- `hitl_example.json`
- `linear_example.json`
- `looping_example.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest configuration that executes tests and conditionally branches… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop journey manifest that specifies a deployment workflow requiring manua… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest configuration that specifies a sequential workflow for generati… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest that configures a retry mechanism for flaky tests, allowing up… | — |

---

See also: [Modules index](index.md) — every module in this run.
