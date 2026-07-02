# code-analyser-repo-5_vr8tho — Architecture

The system adopts a **modular monolith** architecture with two independently deployable FastAPI services—an integration hub API and a Temporal-backed execution service—coexisting with 109 modules that include a large parallel collection of self-contained spike prototypes and shared infrastructure libraries. The module graph is strictly **acyclic** (0 cycles detected), organized into 2 layers, with `config` and `tests` serving as the primary fan-in targets (6 and 3 dependents respectively). This topology reveals a deliberate separation: production services share configuration and testing infrastructure while spike modules like `spikes/HUB-003` and `spikes/HUB-006` remain dependency-light (1 outgoing edge each), preventing prototype coupling from contaminating the deployment surface.

The dominance of `config` as a dependency target signals a **centralized configuration root**, a common pattern in modular monoliths that trades single-point-of-change convenience for potential coupling risk if configuration logic grows into business logic. The absence of cycles and the shallow 2-layer depth suggest intentional layering discipline, though the architecture stops short of service-oriented granularity—both FastAPI services share the same repository and likely the same configuration module, deferring runtime isolation to deployment rather than build-time boundaries. The parallel spike collection introduces a structural **dual-mode** design: production modules evolve under strict dependency hygiene while spikes operate as throw-away exploration vehicles with minimal shared surface.

Concrete module names, dependency fan-out ratios, and layering violations (if any) appear in the **Codebase Guide** and **Reference > Module Dependency Graph** pages below.

**Architecture style.** modular monolith of independently deployable FastAPI services (integration hub API + Temporal-backed execution service) alongside a large parallel collection of self-contained spike prototypes and shared infra libraries

## System diagram

Modules (11 of 109 shown) connected by 9 of 9 aggregated import edge(s). Most depended-on: `config` (6), `tests` (3). Most depending: `spikes/HUB-003` (1), `spikes/HUB-006` (1), `spikes/HUB-006/shim` (1). The graph stratifies into 2 topological layer(s). The dependency graph is acyclic.

```mermaid
graph LR
  config["config"]
  spikes_HUB_003["spikes/HUB-003"]
  spikes_HUB_006["spikes/HUB-006"]
  spikes_HUB_006_shim["spikes/HUB-006/shim"]
  spikes_SHARED_001["spikes/SHARED-001"]
  spikes_SHARED_001_api["spikes/SHARED-001/api"]
  spikes_SHARED_001_enforcement["spikes/SHARED-001/enforcement"]
  spikes_SHARED_001_metadata["spikes/SHARED-001/metadata"]
  spikes_SHARED_001_router["spikes/SHARED-001/router"]
  src_reinvention_ai_integration_hub_services_litellm_service_test["src/reinvention_ai_integration_hub/services/litellm_service/test"]
  tests["tests"]
  src_reinvention_ai_integration_hub_services_litellm_service_test -->|3| config
  spikes_HUB_003 --> tests
  spikes_HUB_006 --> tests
  spikes_HUB_006_shim --> config
  spikes_SHARED_001 --> tests
  spikes_SHARED_001_api --> config
  spikes_SHARED_001_enforcement --> config
  spikes_SHARED_001_metadata --> config
  spikes_SHARED_001_router --> config
```

## Layers

_Topological layers, leaves first. Modules in layer 0 depend on nothing internal; deeper layers depend on shallower ones. Cyclic SCCs collapse to a single layer._

- **Layer 0** (100 module(s)): `.github/instructions`, `.github/workflows`, `bruno-collection/Execution Service`, `bruno-collection/Execution Service/environments`, `bruno-collection/Marketplace API`, `bruno-collection/jounery builder service`, `config`, `db_configration` _(and 92 more)_
- **Layer 1** (9 module(s)): `spikes/HUB-003`, `spikes/HUB-006`, `spikes/HUB-006/shim`, `spikes/SHARED-001`, `spikes/SHARED-001/api`, `spikes/SHARED-001/enforcement`, `spikes/SHARED-001/metadata`, `spikes/SHARED-001/router` _(and 1 more)_


---

**Related surfaces.** [Components](components.md) · [Overview / architecture-diagram](../overview/architecture-diagram.md)
