# Module — `spikes/SHARED-002/services/hub` (LLD)

The `spikes/SHARED-002/services/hub` module serves as an orchestration boundary for journey requests, exposing a two-symbol public surface—`JourneyRequest` and `run_journey`—over a REST endpoint on port 8000. With zero fan-in and zero fan-out to in-repo modules, this is a composition root that stands alone as a containerized FastAPI microservice, forwarding client payloads via HTTP to an external memory service rather than coupling to internal application layers. The Dockerfile and `main.py` together define the deployable artifact, configured for uvicorn hot-reload during development.

Because the module claims no dependency on sibling modules and is depended upon by none, it represents an isolated spike architecture: no shared domain logic, no layered imports, and no risk of cyclic coupling. The single external collaborator—the memory service HTTP endpoint—is the sole side-effect surface, making the orchestration path trivially traceable. This isolation trades off code reuse for deployment independence, a reasonable posture for exploratory spike work but one that would degrade maintainability if the pattern proliferated without consolidation into a shared service layer.

For the two files that implement this service and the rationale behind the containerized deployment, consult the Codebase Guide entry for `spikes/SHARED-002/services/hub`.

_Domain hint: `Microservice orchestration / journey request routing`_

## Responsibility

Provides a containerized FastAPI-based Hub service that acts as an orchestration layer, receiving journey requests from clients and forwarding them via HTTP to a downstream memory service for persistence. Runs as an isolated microservice (per the graph, no in-repo module dependencies) exposing a REST endpoint on port 8000, deployable via the included Dockerfile with uvicorn hot-reload.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `JourneyRequest`
- `run_journey`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker image for the Hub service using Python 3.12 slim base, installing dependencies f… | — |
| `spikes/SHARED-002/services/hub/main.py` | Implements a FastAPI hub service that receives journey requests and forwards them to a memory ser… | `JourneyRequest`, `run_journey` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
