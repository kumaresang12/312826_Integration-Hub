# code-analyser-repo-hqyadf9e — Components

The Integration Hub decomposes into 110 modules across two architectural layers, connected by 9 dependency edges with zero detected cycles — a signal of deliberate layering discipline. The `config` directory emerges as the system's highest fan-in artifact (6 inbound dependencies), positioning static JSON configuration as a shared kernel rather than a side-effect surface; this is consistent with a read-only reference data pattern where environment-specific overrides live elsewhere. The `tests` directory shows moderate fan-in (3), suggesting test utilities or fixtures reused across the suite rather than inline test definitions.

Fan-out is notably constrained: the heaviest emitters are spike modules (`HUB-003`, `HUB-006`, and `HUB-006/shim`), each with a single outgoing edge. This shallow fan-out across 110 modules implies either a highly partitioned design with minimal cross-cutting concerns, or that the majority of modules are leaf nodes — terminal application entry points, CLI commands, or isolated service adapters. The absence of a dominant composition root (no module with fan-out in the double digits) suggests either federated initialization across multiple mains, or that dependency injection wiring occurs outside the modules captured here.

Concrete module naming, responsibility text, and inter-module edges are catalogued in the **Reference — Codebase Guide**, where directory-level READMEs and dependency graphs render the fine-grained structure. For environment-driven configuration that overrides the static `config` artifacts, consult **Operations — Configuration**.

## Most depended-on components

| Module | Fan-in | Responsibility |
|---|---|---|
| `config` | 6 | Central repository for static JSON configuration and documentation used across the Integration Hub. Provide… |
| `tests` | 3 | Provides the test suite for the Reinvention AI Integration Hub, covering unit and integration tests across… |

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
