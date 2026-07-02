# code-analyser-repo-bkaeruvu — Components

The system exhibits a clean two-layer architecture with 110 modules and zero cyclic dependencies, reflecting disciplined module boundaries and a well-factored composition strategy. The `config` directory emerges as the central nexus with a fan-in of 6, serving as the static configuration repository for the Integration Hub; this concentration suggests configuration is consumed broadly across subsystems rather than scattered through ad-hoc sources. The absence of a dominant fan-out leader—top modules like `spikes/HUB-003` and `spikes/HUB-006` show only single outgoing edges—indicates a system still in exploratory phases or one that deliberately isolates experimental paths from core logic.

The low edge count (9 edges across 110 modules) signals either aggressive modularization with minimal cross-cutting concerns or a codebase where many modules are leaf nodes or singletons with narrow scope. This topology avoids the coupling risks of a star-shaped dependency graph but raises questions about whether shared abstractions exist or if responsibilities are duplicated. The `tests` directory's fan-in of 3 confirms it consumes production modules for validation but does not serve as a composition root, keeping test harnesses appropriately downstream.

Concrete module names, fan-in/fan-out relationships, and the full dependency graph are detailed in the **Reference: Codebase Guide** section below, where each directory's stated responsibility and edge list clarify how configuration flows and where spike boundaries live.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Central repository of static JSON configuration and documentation for the Integration Hub. Holds sample see… |
| `tests` | 3 | (no responsibility returned) |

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
