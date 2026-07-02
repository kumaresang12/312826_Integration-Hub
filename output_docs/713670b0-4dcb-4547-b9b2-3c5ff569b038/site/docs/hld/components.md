# code-analyser-repo-5_vr8tho — Components

This page dissects the system's 110 modules into their structural responsibilities and dependency patterns. With only two architectural layers and zero import cycles, the codebase exhibits a strictly hierarchical design where every dependency flows in a single direction. The `config` directory anchors the composition root with a fan-in of six, meaning half a dozen modules reach inward to consume its static JSON and Markdown seed data—this reveals a design choice to externalize parameterization rather than hard-code domain logic. The `tests` directory shows moderate fan-in of three, typical for suites that verify cross-cutting concerns, while the spike directories (`spikes/HUB-003`, `spikes/HUB-006`) exhibit minimal fan-out of one each, confirming their isolation as exploratory workstreams rather than weight-bearing abstractions.

The absence of cycles and the low layer count together suggest the system has not yet experienced the coupling pressure that comes from feature accretion or emergent cross-module invariants. Nine total edges across 110 modules implies a remarkably sparse dependency graph—either the modules are largely side-effect leaves or the substrate predates integration of shared service adapters. The fan-in leaders point to where volatility will ripple: changes to `config` assets propagate to six dependents, making schema stability a first-order concern for minimizing churn.

Concrete module names, fan metrics by directory, and the full dependency graph are enumerated in the **Reference / Codebase Guide** section below.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Holds static JSON and Markdown configuration assets that seed and parameterize the Integration Hub platform… |
| `tests` | 3 | Provides the pytest-based test suite and testing utilities for the reinvention AI integration hub, covering… |

## Composition roots

_Modules with the highest out-degree — they orchestrate the most collaborators and are the natural place to start a code walk._

| Module | Fan-out |
|---|---|
| `spikes/HUB-003` | 1 |
| `spikes/HUB-006` | 1 |
| `spikes/HUB-006/shim` | 1 |
| `spikes/SHARED-001` | 1 |
| `spikes/SHARED-001/api` | 1 |


---

**Related surfaces.** [Codebase Guide (per-module pages)](../modules/index.md) · [Architecture](architecture.md)
