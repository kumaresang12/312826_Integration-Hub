# Module — `spikes/HUB-003/manifests` (LLD)

The `spikes/HUB-003/manifests` module holds four example JSON manifests—`linear_example.json`, `branching_example.json`, `looping_example.json`, and `hitl_example.json`—that demonstrate different workflow patterns for a journey orchestration engine under investigation in the HUB-003 spike. Each file models a distinct control-flow idiom: linear sequential steps (build, test, package), conditional branching (deploy on success, file bug ticket on failure), retry loops with max-attempt guards for flaky tests, and human-in-the-loop approval gates before production deployment. These manifests serve as reference configurations or test fixtures rather than executable code.

The module sits completely isolated in the dependency graph—zero fan-in, zero fan-out—which is expected for static declarative data that an execution engine would load at runtime rather than import programmatically. No other module imports these files, and they import nothing themselves. This isolation simplifies evolution of the manifest schema during the spike without ripple effects, though it also means discoverability depends entirely on documentation or convention rather than compiler-enforced references.

For the file-level breakdown of each manifest's structure and the specific journey patterns they encode, consult the Codebase Guide entry for `spikes/HUB-003/manifests`.

_Domain hint: `Workflow/pipeline orchestration manifests (CI/CD journey definitions)`_

## Responsibility

Provides example JSON manifests demonstrating different journey workflow patterns for the HUB-003 spike: linear (sequential build/test/package), branching (conditional deploy vs. bug-ticket based on test results), looping (retry-with-max-attempts for flaky tests), and human-in-the-loop (manual approval before production deploy). These serve as reference or fixture configurations for a journey/pipeline execution engine. The module is isolated in the dependency graph — no code imports from or is imported by it, consistent with it being static manifest data.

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
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest configuration that executes tests and conditionally branches… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop journey manifest that specifies a deployment workflow requiring manua… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest configuration that specifies a sequential workflow for generati… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest that configures a retry mechanism for flaky tests, allowing up… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__manifests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
