# code-analyser-repo-7wur7mhr — Architecture

The codebase presents as a **modular monolith with spike/prototype sidecars**: two FastAPI services (integration hub and execution service) orchestrating Temporal workflows, surrounded by 109 modules that maintain deliberate isolation. The static dependency graph is strikingly sparse—only 9 edges across 110 modules—with almost all coupling funneled through the shared `config` module (6 incoming dependencies) and `tests` (3 incoming). This topology is a conscious trade-off: runtime composition via environment-driven configuration and Temporal workflow dispatch replaces compile-time wiring, yielding zero import cycles but creating a **fan-in coupling point** at `config` and deferring integration guarantees to runtime. The spike directories (`spikes/HUB-003`, `spikes/HUB-006`) each show exactly one outgoing dependency, signaling prototype code deliberately walled off from the production surface.

The two-layer architecture and acyclic structure confirm strict layering discipline, yet the near-absence of cross-module imports suggests **composition happens outside the Python module graph**—likely in Temporal workflow definitions, FastAPI route registration, or deployment manifests. This pattern suits rapid experimentation (spikes remain independent) but expands the side-effect surface: integration bugs manifest as workflow failures or config drift rather than import errors. The architecture's health depends on strong contract enforcement at the Temporal boundary and rigorous configuration schema validation, neither visible in static import analysis.

Concrete module topology, the full 109-module roster, and inter-service contracts appear in **Reference » Codebase Guide**; environment-driven assembly points and Temporal worker registration live in **Configuration** and **Operations**.

**Architecture style.** modular monolith with spike/prototype sidecars — a Temporal-backed workflow orchestration platform composed of two FastAPI services (integration hub + execution service) plus a large collection of isolated exploratory spikes; the near-empty dependency graph (edges only through shared `config` and `tests`) reflects loose runtime composition rather than tight static coupling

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
