# code-analyser-repo-bkaeruvu — Architecture

The system adopts a **modular monolith** architecture with two runtime services—Integration Hub API and Execution Service—sharing infrastructure (Temporal, LiteLLM, Kafka, Keycloak) via lazy-loaded package imports rather than network boundaries. A notable design choice surfaces in the dependency graph: the `config` module acts as a shared composition root with six inbound edges, centralizing environment-variable contracts and service bootstrap across both runtime processes. The presence of spike-driven R&D sandboxes (`spikes/HUB-003`, `spikes/HUB-006`) alongside production modules suggests an active experimentation surface; these spikes exhibit minimal fan-in (one outgoing dependency each), isolating exploratory code from the stable core. The graph remains **acyclic** (0 cycles detected across 110 modules), preserving compile-time guarantees and avoiding the coupling pathologies common in monolith sprawl.

Layer analysis reveals a shallow two-tier structure, with FastAPI handling the HTTP surface and business logic living in a loosely coupled module forest. The `tests` module's position as the third-most-depended-on target (three edges) indicates shared test utilities or fixtures, a pattern that can evolve into a layering violation if production code begins importing from it. The architecture's chief trade-off is operational simplicity (single deployment artifact, no inter-service versioning) against the coupling risk inherent in a shared `config` root and the discipline required to prevent cyclic growth as the module count scales. Concrete module topology, import edges, and detected deviations appear in **Reference / Codebase Guide**.

**Architecture style.** modular monolith with spike-driven R&D sandboxes (two runtime services — Integration Hub API and Execution Service — composed via lazy-loaded packages over shared Temporal, LiteLLM, Kafka, and Keycloak infrastructure)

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
