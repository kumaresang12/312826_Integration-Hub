# code-analyser-repo-gord7d8b — Components

The Integration Hub organizes itself into 110 modules across two architectural layers, with zero cyclic dependencies detected—a clean layering discipline that simplifies reasoning about data flow and side-effect boundaries. The `config` directory emerges as the primary composition root with a fan-in of six, serving static JSON configuration and sample tenant data to downstream subsystems; this centralization creates a single source of truth for environment-specific parameters but also establishes a coupling point that warrants careful versioning. The `tests` directory shows moderate fan-in (three dependents), indicating that shared test utilities or fixtures are consumed by multiple test suites, which is typical for integration-heavy systems where mock service stubs must be reused.

Fan-out leaders are confined to the `spikes` namespace—experimental modules (`HUB-003`, `HUB-006`, and its `shim` submodule) each projecting exactly one outgoing dependency. This pattern suggests these are exploratory or prototype components with narrow integration surfaces, likely isolated from production paths to prevent premature stabilization of unproven abstractions. The low fan-out ceiling across the system implies that most modules consume rather than orchestrate, which is consistent with a hub architecture where adapters and connectors dominate the module inventory.

Concrete dependency graphs, per-module import matrices, and the two-layer decomposition render in the tables below. For runtime wiring and environment variable binding, see **Configuration**; for directory-level ownership and build artifact locations, consult the **Codebase Guide**.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Provides static JSON configuration and sample data used across the Integration Hub, including tenant config… |
| `tests` | 3 | Provides the automated test suite for the `reinvention_ai_integration_hub` project, covering unit and integ… |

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
