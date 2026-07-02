# code-analyser-repo-ndngakzq — Architecture

The system presents as a **modular monolith with spike-driven R&D satellites**: two cooperating FastAPI services—`reinvention_ai_integration_hub` and `execution_service`—coordinate over HTTP and Temporal workflows rather than sharing imports, while isolated `spikes/HUB-*` prototypes explore design alternatives without coupling to the main runtime. The `config` module acts as the sole composition root (six inbound dependencies), centralizing environment bootstrapping and avoiding scattered singleton manifests; `tests` ranks second (three dependents), suggesting intentional test-infrastructure sharing across service boundaries. With zero cycles and only nine aggregated edges among 110 modules, the layering discipline is strict: services compose via network contracts, not Python imports, sacrificing in-process latency for deployment independence and eliminating the risk of cyclic entanglement between hub routing logic and execution-plane orchestration.

The spike modules (`HUB-003`, `HUB-006`, `HUB-006/shim`) each declare exactly one outgoing dependency, confirming they remain throwaway experiments rather than production participants. Two distinct layers emerge—service runtime and shared infrastructure—with no layering violations detected; the event-library abstraction likely bridges both services without introducing fan-in complexity. This architecture tolerates rapid prototyping (spikes can import anything) while the production surface stays decoupled, though operators must manage two separate process lifecycles and the observability surface spans both HTTP ingress and Temporal task queues.

Concrete module boundaries, import edges, and detected deviation patterns appear in **Reference > Codebase Guide**; service deployment topology and Temporal worker configuration live in **Operations > Deployment Architecture**.

**Architecture style.** modular monolith with spike-driven R&D satellites — two cooperating FastAPI services (`reinvention_ai_integration_hub` and `execution_service`) composed via HTTP/Temporal rather than imports, surrounded by isolated prototype modules and shared infrastructure (config, tests, event-library)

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
