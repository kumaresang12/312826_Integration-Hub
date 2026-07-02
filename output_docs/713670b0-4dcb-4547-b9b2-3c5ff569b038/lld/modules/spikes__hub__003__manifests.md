# Module — `spikes/HUB-003/manifests` (LLD)

The `spikes/HUB-003/manifests` module holds four declarative JSON fixtures demonstrating canonical workflow orchestration patterns for the HUB-003 spike. Its responsibility centers on providing reference manifest configurations—`linear_example.json`, `branching_example.json`, `looping_example.json`, and `hitl_example.json`—that encode sequential pipelines, conditional branching on success/failure, retry loops for flaky operations, and human-in-the-loop approval gates. Each manifest describes a journey with distinct steps spanning code generation, testing, packaging, deployment, notifications, and manual approvals.

The module exhibits zero fan-in and zero fan-out, situating it as a leaf module with no import relationships to the rest of the codebase. This isolation confirms the manifests function purely as fixture or reference data rather than runtime dependencies; no other module consumes these JSON files programmatically. The public surface exposes all four configuration files, signaling they are intended for external inspection or consumption by orchestration tooling, though the dependency graph shows no such consumer yet exists within the spike.

For a complete file-by-file breakdown including individual manifest schemas and step definitions, consult the Codebase Guide entry for `spikes/HUB-003/manifests`.

_Domain hint: `workflow/journey orchestration manifests (CI/CD pipeline configuration)`_

## Responsibility

Provides example journey manifest JSON configurations for the HUB-003 spike, demonstrating four canonical workflow orchestration patterns: linear sequential pipelines (`linear_example.json`), conditional branching on success/failure (`branching_example.json`), retry loops for flaky operations (`looping_example.json`), and human-in-the-loop approval gates (`hitl_example.json`). These manifests serve as reference/fixture data describing declarative pipeline steps for code generation, testing, packaging, deployment, notifications, and manual approvals. The module is isolated in the dependency graph, indicating these are standalone configuration samples not directly imported by other code.

## At a glance

| Dimension | Value |
|---|---|
| Files | 4 |
| Public surface | 4 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__manifests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
