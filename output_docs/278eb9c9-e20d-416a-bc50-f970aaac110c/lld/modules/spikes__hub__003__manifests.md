# Module — `spikes/HUB-003/manifests` (LLD)

The `spikes/HUB-003/manifests` module contains four JSON-format journey manifest configurations that demonstrate distinct workflow orchestration patterns for the HUB-003 spike. Its responsibility is purely declarative: `linear_example.json`, `branching_example.json`, `looping_example.json`, and `hitl_example.json` serve as reference specifications and test fixtures for a journey orchestration engine, illustrating sequential steps, conditional paths, retry logic, and approval gates respectively. With zero fan-in and zero fan-out, this module functions as a leaf in the dependency graph—no other module consumes these manifests programmatically, nor do these JSON files import capabilities from elsewhere.

The public surface consists entirely of static configuration data; all four files are exposed, but their role is to *document* orchestration semantics rather than enforce them at compile time. This isolation means the manifests can evolve freely during the spike without cascading changes, though it also signals that the orchestration engine consuming them lives elsewhere in the codebase. A reader expecting to trace how `branching_example.json` influences runtime behavior will need to locate the engine's manifest-loading logic in a separate module.

For a complete file listing and individual file purposes within `spikes/HUB-003/manifests`, consult the Codebase Guide entry for this module.

_Domain hint: `Workflow orchestration / journey manifest specification`_

## Responsibility

Provides example journey manifest configurations in JSON format for the HUB-003 spike, demonstrating four distinct workflow orchestration patterns: linear (sequential steps), branching (conditional paths), looping (retry logic), and human-in-the-loop (approval gates). These declarative manifests serve as reference specifications and test fixtures for a journey/workflow orchestration engine. The module is isolated in the dependency graph, functioning purely as static configuration data.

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
| `spikes/HUB-003/manifests/branching_example.json` | Defines a branching journey manifest configuration that orchestrates a test-then-conditionally-br… | — |
| `spikes/HUB-003/manifests/hitl_example.json` | Defines a human-in-the-loop journey manifest configuration that specifies a deployment workflow r… | — |
| `spikes/HUB-003/manifests/linear_example.json` | Defines a linear journey manifest configuration that specifies a sequential workflow for generati… | — |
| `spikes/HUB-003/manifests/looping_example.json` | Defines a looping journey manifest configuration for retrying flaky tests up to 3 times, with not… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__003__manifests.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
