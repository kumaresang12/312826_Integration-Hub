# code-analyser-repo-h966g2wo — Architecture

The codebase is organized as a **modular monolith** comprising two runtime services—the Integration Hub API and the Execution Service—composed via lazy-loaded packages over shared infrastructure: Temporal for orchestration, LiteLLM for model abstraction, Kafka for eventing, and Keycloak for identity. The architecture supports **spike-driven R&D sandboxes** (`spikes/HUB-003`, `spikes/HUB-006`), isolating experimental work from production pathways while allowing controlled promotion of proven patterns. The `config` module acts as the system's composition root with 6 inbound dependencies, centralizing environment-driven wiring and reducing coupling to external service topology. The dependency graph is strictly acyclic (0 cycles across 111 modules, 9 aggregated edges), enforcing unidirectional flow and preventing hidden layering violations. The FastAPI framework anchors the HTTP surface, while the two-layer structure separates domain logic from infrastructure adapters without introducing premature service boundaries.

The `tests` module appears as a high-fanin dependency target (3 edges), indicating shared fixtures or test utilities that risk becoming an accidental composition root if not governed; coupling production modules to test harness state would constitute a layering violation. The spike modules show minimal outgoing dependencies (1 each), confirming their sandbox isolation and preventing premature leakage of unstable abstractions into the mainline. This modular-monolith stance defers distributed-system complexity until business capability boundaries stabilize, trading network-failure modes for in-process call semantics and simplified transactional reasoning. Concrete module names, dependency edges, and the full 109-module topology are detailed in **Reference → Codebase Guide → Module Dependency Graph**.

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
