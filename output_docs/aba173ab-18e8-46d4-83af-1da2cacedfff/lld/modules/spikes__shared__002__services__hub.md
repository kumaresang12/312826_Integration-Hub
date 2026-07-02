# Module — `spikes/SHARED-002/services/hub` (LLD)

The `spikes/SHARED-002/services/hub` module implements the hub microservice—a FastAPI application that orchestrates journey workflows by accepting `JourneyRequest` payloads on a POST endpoint and forwarding enriched data to a downstream memory service over HTTP. Its public surface exports `app` (the ASGI application), `JourneyRequest` (the inbound schema), and `run_journey` (the orchestration handler), all defined in `main.py`. The module's containerization is governed by the accompanying `Dockerfile`, which specifies a Python 3.12-slim base, uvicorn on port 8080, and hot-reload during development.

Both fan-in and fan-out are zero within the repository's static dependency graph, meaning no other in-repo module imports this code. Instead, the hub communicates with peer services—specifically the memory service—via runtime HTTP calls using `httpx`, a pattern typical of microservice spikes where inter-service boundaries are API contracts rather than direct code dependencies. This isolation simplifies testing the hub in a sidecar context but also means any failures in the HTTP integration surface will only appear at runtime, not during static analysis.

Refer to the **Codebase Guide** entry for `spikes/SHARED-002/services/hub` to see the complete file manifest and line-level details for `main.py` and the `Dockerfile`.

_Domain hint: `Journey orchestration hub in a microservices architecture (SHARED-002 spike)`_

## Responsibility

Provides the `hub` microservice — a FastAPI application exposing a POST endpoint that receives `JourneyRequest` payloads and orchestrates journeys by forwarding data via `httpx` to a downstream memory service. Packaged as a container via a `Dockerfile` (Python 3.12-slim, uvicorn on port 8080 with hot reload). The dependency graph shows this module as isolated with no in-repo fan-in or fan-out, so it interacts with peer services only over HTTP at runtime.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `JourneyRequest`
- `run_journey`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Dockerfile that defines a containerized environment for the hub service. It uses Python 3.12-slim… | `Docker image for hub service` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI-based hub service that receives journey requests and orchestrates… | `JourneyRequest`, `run_journey`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
