# code-analyser-repo-7wur7mhr — Components

The system exhibits a clean two-layer architecture with 110 modules and zero cyclic dependencies, suggesting deliberate compositional discipline. The `config` directory serves as a shared configuration hub with the highest fan-in at 6 dependents, centralizing static JSON manifests and sample data to avoid repetition across consuming modules. The `tests` directory follows with fan-in of 3, positioned as a cross-cutting concern that exercises multiple subsystems. Low fan-out values (all ≤1) across spike directories indicate these are terminal leaves in the dependency graph—exploratory modules that integrate platform capabilities but are not themselves depended upon, a pattern consistent with experiment isolation and preventing premature abstraction of prototype code.

The absence of cycles and the modest layer count point to a system still establishing its composition boundaries; no single module has emerged as a heavyweight composition root orchestrating dozens of transitive dependencies. The `config` module's role as a fan-in leader suggests configuration-as-dependency rather than pushed-configuration patterns, binding consumers to a shared schema surface. This trades flexibility for discoverability: any configuration change ripples visibly through the 6 dependents, but the coupling surface is narrower than environment-variable injection would yield.

Concrete module paths, layer assignments, and the full dependency matrix are detailed in the **Reference / Codebase Guide** section, while environment-driven overrides and runtime configuration behavior are documented under **Configuration**.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Central repository of static JSON configuration files and sample data used across the platform, including L… |
| `tests` | 3 | Provides the automated test suite for the wider `reinvention_ai_integration_hub` project. Contains pytest-b… |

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
