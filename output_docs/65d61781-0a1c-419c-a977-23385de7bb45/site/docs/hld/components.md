# code-analyser-repo-n6w6f6ti — Components

The repository exhibits clean layering across 110 modules organized into two strata, with zero detected cycles—a deliberate constraint that keeps dependency flow unidirectional and refactoring tractable. The `config` directory serves as the system's static composition root (fan-in of 6), surfacing the design decision to centralize JSON-seeded parameterization outside code rather than scatter environment bindings or constructor arguments through the tree. This approach trades slight rigidity for explicit configuration drift visibility, a reasonable bet for a hub that bridges heterogeneous AI services where contract changes must remain auditable.

Fan-out is exceptionally low; `spikes/HUB-003`, `HUB-006`, and its `shim` subdirectory each emit exactly one outgoing dependency, signaling that experimental or adapter modules stay tightly scoped and never proliferate coupling. The `tests` directory draws from three upstream sources, implying either a narrow fixture surface or a deliberate avoidance of high-level integration test sprawl. Together these metrics suggest a codebase still in early scaffold phase or one that religiously prunes transitive reach—either way, the side-effect surface remains small.

Concrete module boundaries, layering rules, and the JSON schema that `config` enforces are detailed in the **Reference / Codebase Guide** section; runtime service wiring and environment variable overrides appear under **Operations / Configuration**.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Central static configuration directory holding JSON files that seed and parameterize the platform: LLM mode… |
| `tests` | 3 | Provides the pytest-based test suite for the reinvention_ai_integration_hub project, covering unit and inte… |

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
