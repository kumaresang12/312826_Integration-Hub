# code-analyser-repo-afbcz2pr — Components

The component architecture reveals a 118-module system organized into two distinct layers with no cyclic dependencies, suggesting deliberate separation between stable abstractions and evolving concerns. The `config` directory stands as the primary integration point with six inbound dependencies, functioning as the system's immutable truth store for static JSON configuration and documentation; this fan-in pattern indicates that downstream modules query configuration rather than embedding it, preserving testability and deployment flexibility. The `tests` directory shows moderate coupling (three dependencies), which is expected for a verification harness but worth monitoring to prevent test code from becoming a composition root by accident.

Fan-out is intentionally constrained: the `spikes/` namespace—encompassing `HUB-003`, `HUB-006`, and `HUB-006/shim`—exhibits single-dependency footprints characteristic of experimental or adapter modules that wrap external integrations without bleeding concerns across boundaries. This low fan-out ceiling (max one outgoing edge per spike) suggests either nascent development or deliberate bulkheading to isolate API exploration from the stable core. The absence of cycles across 118 modules is non-trivial and implies either enforcement tooling or disciplined layering conventions that prevent downstream modules from reaching back into their callers.

The concrete module listing, dependency graph, and layer assignments are detailed in the **Codebase Guide – Module Reference** section, while the JSON schema governing `config/` artifacts is documented under **Configuration – Static Manifests**.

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
