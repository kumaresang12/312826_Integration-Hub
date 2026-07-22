# code-analyser-repo-o8tcn_xw — Components

The system exhibits a clean, cycle-free dependency graph across 117 modules organized into two architectural layers with only nine inter-module edges—an unusually low coupling density that suggests deliberate encapsulation or a nascent codebase. The `config` directory acts as the dominant fan-in leader with six incoming dependencies, positioning it as the system's central configuration surface where bootstrap parameters and tuning data converge; this fan-in pattern flags `config` as a potential bottleneck if any module writes back to it at runtime, though the "static JSON" constraint mitigates that risk. The `tests` directory with three incoming references serves as the secondary composition point for test utilities, while the `spikes/` namespace shows isolated exploration modules (`HUB-003`, `HUB-006`, `HUB-006/shim`) each with exactly one outgoing dependency, indicating throwaway prototypes that have not yet collapsed into the main architecture.

The absence of cycles and the sparse edge count reflect either rigorous layering discipline or early-stage modularity where major subsystems remain loosely coupled. The low fan-out across spikes suggests experimentation remains quarantined from production surfaces, though the persistence of these directories in the substrate hints they may graduate to first-class components if retained. For concrete module paths, dependency edges, and per-directory responsibility statements, consult the **Reference / Codebase Guide** and the detailed dependency matrix in **Architecture / Module Dependencies**.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Central repository of static JSON configuration and documentation used to bootstrap and tune the Integratio… |
| `tests` | 3 | Provides the test suite and test utilities for the reinvention_ai_integration_hub project, covering unit an… |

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
