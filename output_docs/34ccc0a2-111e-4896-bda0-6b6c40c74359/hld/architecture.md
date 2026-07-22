# code-analyser-repo-sg9xr26f — Architecture

The system adopts a **modular monolith** architecture with a deliberate isolation pattern for experimental work: production modules coexist with `spikes/` sandboxes that never couple back into the core. The graph remains strictly acyclic across 117 modules, with `config` serving as the composition root (fan-in of 6) and `tests` as the shared test harness (fan-in of 3). Two distinct layers emerge—production domain logic and the spike surface—and the absence of cycles indicates disciplined boundary enforcement at import time.

FastAPI anchors the runtime, suggesting a synchronous HTTP service model rather than event-driven or batch architecture. The spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/HUB-006/shim`) exhibit minimal outgoing dependencies (1 each), confirming their sandbox contract: they consume stable interfaces from `config` or `tests` but contribute nothing to the dependency graph. This pattern tolerates exploratory churn without contaminating invariants in the production modules.

The low edge density (9 aggregated imports for 117 modules) implies either a highly decoupled design or incomplete module activation. The absence of layering violations and the single composition root (`config`) reinforce a **ports-and-adapters** sensibility—configuration wires collaborators, and the spike boundary acts as a bulkhead. Concrete module names, import paths, and dependency adjacency matrices live in **Reference > Codebase Guide**.

**Architecture style.** modular monolith with isolated spike sandboxes

## System diagram

Modules (11 of 120 shown) connected by 9 of 9 aggregated import edge(s). Most depended-on: `config` (6), `tests` (3). Most depending: `spikes/HUB-003` (1), `spikes/HUB-006` (1), `spikes/HUB-006/shim` (1). The graph stratifies into 2 topological layer(s). The dependency graph is acyclic.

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

- **Layer 0** (111 module(s)): `.github/instructions`, `.github/workflows`, `bruno-collection/Execution Service`, `bruno-collection/Execution Service/environments`, `bruno-collection/Marketplace API`, `bruno-collection/jounery builder service`, `config`, `db_configration` _(and 103 more)_
- **Layer 1** (9 module(s)): `spikes/HUB-003`, `spikes/HUB-006`, `spikes/HUB-006/shim`, `spikes/SHARED-001`, `spikes/SHARED-001/api`, `spikes/SHARED-001/enforcement`, `spikes/SHARED-001/metadata`, `spikes/SHARED-001/router` _(and 1 more)_


---

**Related surfaces.** [Components](components.md) · [Overview / architecture-diagram](../overview/architecture-diagram.md)
