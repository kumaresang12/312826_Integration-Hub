# Module — `spikes/SHARED-002/services/hub` (LLD)

The `spikes/SHARED-002/services/hub` module packages a containerized FastAPI application that serves as a journey orchestration hub, exposing the `app` instance, the `run_journey` coroutine, and the `JourneyRequest` data model alongside a Docker image listening on port 8080. With zero fan-in and zero fan-out within the repository, this module sits in complete isolation from the rest of the codebase—all its collaborators are external services reached over HTTP. Specifically, it forwards incoming journey requests to a downstream memory service via httpx, making it a leaf node in the inter-module dependency graph but a composition root for outbound HTTP traffic.

The public surface is deliberately narrow: `main.py` exports the FastAPI app and the journey-handling endpoint, while the `Dockerfile` captures the runtime contract (Python 3.12-slim base, uvicorn on port 8080). Because no other module in this repo imports from `hub`, changes here cannot ripple through in-process call chains—breakage would surface only at the HTTP boundary when the memory service or a consumer fails to honor the contract. This isolation simplifies local testing and deployment but obscures the module's true coupling, which lives in the network topology rather than the import graph.

For a file-level breakdown of `Dockerfile` and `main.py`, consult the **Codebase Guide** entry for `spikes/SHARED-002/services/hub`.

_Domain hint: `Journey/request orchestration hub in a microservice architecture`_

## Responsibility

Provides a containerized FastAPI-based `hub` service that exposes an HTTP endpoint for receiving journey requests and forwards them to a downstream memory service for storage. The module packages both the application code (`main.py`) and its runtime environment (`Dockerfile`) serving via uvicorn on port 8080. Per the graph block, this module is isolated with no in-repo fan-in or fan-out, so its collaborators are external services (the memory service) reached over HTTP rather than other modules in this codebase.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 4 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `run_journey`
- `JourneyRequest`
- `Docker image (port 8080)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker container image for the hub service using Python 3.12-slim as the base, installi… | `Docker image`, `exposed port 8080` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI-based hub service that receives journey requests via HTTP POST end… | `JourneyRequest`, `run_journey`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
