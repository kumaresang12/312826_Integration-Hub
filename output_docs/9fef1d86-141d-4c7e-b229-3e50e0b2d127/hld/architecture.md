# code-analyser-repo-afbcz2pr — Architecture

This system follows a **modular monolith** architecture anchored by a FastAPI web layer and an embedded Temporal-based execution service. The 118-module structure is acyclic (zero cycles detected) with shallow two-layer depth, indicating deliberate separation between domain logic and infrastructure concerns. The `config` module acts as the primary fan-in point (six incoming edges), serving as the composition root where environment-driven settings and cross-cutting dependencies converge—a pattern that centralizes configuration but creates coupling risk if not bounded by interface contracts.

The substrate reveals a constellation of isolated architectural **spikes**—experimental modules like `spikes/HUB-003` and `spikes/HUB-006` that each reach into `config` but remain otherwise disconnected from the main graph. This suggests controlled exploration of new capabilities without polluting the core domain, though the spikes' reliance on shared configuration hints at emerging invariants that may warrant promotion to stable abstractions. The `tests` module's appearance as the second-most-depended-upon target (three edges) is unusual; typically test fixtures don't appear in production import graphs unless test utilities have bled into application code, a layering smell worth auditing.

Concrete module boundaries, import relationships, and the full 117-module topology are documented in the **Reference** section. Temporal workflow definitions and service composition details live under **Operations**. The spike modules' experimental scope and graduation criteria appear in the **Codebase Guide**.

**Architecture style.** modular monolith with embedded Temporal-based execution service and a constellation of isolated architectural spikes

## System diagram

Modules (11 of 117 shown) connected by 9 of 9 aggregated import edge(s). Most depended-on: `config` (6), `tests` (3). Most depending: `spikes/HUB-003` (1), `spikes/HUB-006` (1), `spikes/HUB-006/shim` (1). The graph stratifies into 2 topological layer(s). The dependency graph is acyclic.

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

- **Layer 0** (108 module(s)): `.github/instructions`, `.github/workflows`, `backend/src/app/models`, `bruno-collection/Execution Service`, `bruno-collection/Execution Service/environments`, `bruno-collection/Marketplace API`, `bruno-collection/jounery builder service`, `config` _(and 100 more)_
- **Layer 1** (9 module(s)): `spikes/HUB-003`, `spikes/HUB-006`, `spikes/HUB-006/shim`, `spikes/SHARED-001`, `spikes/SHARED-001/api`, `spikes/SHARED-001/enforcement`, `spikes/SHARED-001/metadata`, `spikes/SHARED-001/router` _(and 1 more)_


---

**Related surfaces.** [Components](components.md) · [Overview / architecture-diagram](../overview/architecture-diagram.md)
