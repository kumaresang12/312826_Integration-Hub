# code-analyser-repo-h966g2wo — Components

The Integration Hub exhibits a two-layer architecture spanning 111 modules with no cyclic dependencies—a deliberate constraint that enforces unidirectional data flow and simplifies reasoning about transitive effects. The `config` directory serves as the system's highest fan-in component (6 inbound edges), acting as a shared kernel of static JSON manifests consumed across domain boundaries; this coupling is acceptable because configuration remains immutable at runtime and changes propagate via deployment rather than side-effect. The lack of a dominant composition root in the fan-out rankings—`spikes/HUB-003`, `spikes/HUB-006`, and its `shim` subdirectory each exhibit minimal outgoing dependencies—suggests either a distributed initialization strategy or that these spike modules represent exploratory code not yet integrated into the production dependency graph.

The low edge-to-module ratio (9 edges across 111 modules) indicates either aggressive decoupling or incomplete instrumentation of implicit dependencies—inversion-of-control containers, message brokers, or filesystem-based contracts won't appear in static analysis. The two-layer partition likely reflects a clean separation between infrastructure primitives and application logic, though the absence of intermediate layers may concentrate integration complexity at the boundary. The `tests` directory's fan-in of 3 without a stated responsibility hints at shared test fixtures or utilities that cross component boundaries, a minor layering smell if production code depends on test infrastructure.

Concrete module responsibilities, inter-component contracts, and the rationale for the spike-heavy fan-out surface are detailed in **Reference → Codebase Guide** and **Operations → Build & Deployment Topology**.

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
