# code-analyser-repo-hqyadf9e — Architecture

The system's 110-module structure reflects a **modular monolith** partitioned into two FastAPI services—an integration hub and an execution service—with Temporal handling async orchestration and LiteLLM as the inference proxy. The architecture is strictly acyclic (0 cycles detected) and exhibits shallow layering (2 layers), indicating a deliberate choice for horizontal feature slicing over deep vertical hierarchies. The `config` module emerges as the composition root with 6 inbound edges, establishing system-wide settings and dependency injection, while `tests` is the only other shared surface (3 dependents), suggesting minimal cross-feature coupling and a bias toward feature autonomy.

A parallel `spikes/*` workspace houses self-contained prototypes that share only `config` and `tests`, isolating experimental code from production modules without introducing coupling debt. The 9 aggregated import edges across 109 core modules signal a sparse dependency graph—feature packages remain loosely coupled, and no layering violations appear. The spike modules (`HUB-003`, `HUB-006`, `HUB-006/shim`) each carry a single outbound dependency, reinforcing the design constraint that POCs remain hermetic. This separation pattern trades navigability (the spike tree is not integrated) for the ability to prototype without polluting the main graph.

The concrete module topology, import paths, and layering depth are detailed in **Codebase Guide**; service deployment boundaries and FastAPI/Temporal runtime contracts live in **Operations**.

**Architecture style.** modular monolith with a spike/prototype workspace — two FastAPI services (integration hub + execution service) composed of loosely-coupled feature packages, fronted by a LiteLLM proxy and backed by Temporal, with a parallel `spikes/*` tree of self-contained POCs (only `config` and `tests` shared across them)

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
