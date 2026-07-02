# code-analyser-repo-ic1e0gn6 — Architecture

The platform implements a service-oriented architecture with two independently-deployable production services—`reinvention_ai_integration_hub` (a FastAPI-based API service) and `execution_service` (a Temporal orchestrator)—that communicate via HTTP and Temporal rather than shared-process coupling. This deliberate service boundary preserves independent deployability and isolates side-effect surfaces, though it introduces network hop latency and dual-runtime operational complexity. Surrounding these services is a large exploratory spike portfolio (`spikes/*`) and infrastructure satellites (k8s, migrations, event-library) that form loosely-coupled, independently-evolving modules; the spike sandbox pattern allows rapid prototyping without contaminating production composition roots.

The 110-module graph is acyclic with two detected layers, anchored by `config` as the primary fan-in dependency target (6 inbound edges) and `tests` as the secondary (3 inbound). This fanout topology suggests `config` serves as the platform's invariant kernel—environment bindings, feature flags, and cross-service constants—while the absence of cycles confirms disciplined layering enforcement. The spike modules (`spikes/HUB-003`, `spikes/HUB-006`, `spikes/HUB-006/shim`) exhibit minimal outbound coupling (one dependency each), consistent with ephemeral exploration that avoids deep integration.

Concrete module manifests, dependency edges, and service boundary contracts are detailed in the Reference and Codebase Guide sections; runtime orchestration and deployment topology appear under Operations.

**Architecture style.** modular monolith of independently-deployable services surrounded by a large exploratory spike portfolio — the two production services (`reinvention_ai_integration_hub` API and `execution_service` Temporal orchestrator) communicate over HTTP/Temporal rather than in-process, while `spikes/*` and infrastructure modules (k8s, migrations, event-library) form loosely-coupled satellites; shape is best described as a service-oriented platform with a spike/prototype sandbox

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
