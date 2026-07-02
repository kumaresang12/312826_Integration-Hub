# Module — `spikes/SHARED-002/services/hub` (LLD)

The `spikes/SHARED-002/services/hub` module implements a FastAPI-based HTTP gateway that accepts `JourneyRequest` payloads and proxies them to a downstream memory service over the network. Its public surface exposes `app` (the FastAPI instance), `JourneyRequest` (the inbound schema), and `run_journey` (the orchestration logic), alongside a `Dockerfile` that packages the service with Python 3.12 and uvicorn for hot-reload during development. The module exhibits zero fan-in and zero fan-out within the repository, confirming it operates as an isolated network endpoint rather than a library consumed by other Python modules.

This isolation is intentional for a spike service: the hub communicates with peer services—specifically a memory backend configured via environment variable—using `httpx` for outbound HTTP calls, which bypasses import-time coupling entirely. The absence of in-repo collaborators means reviewers should expect no shared types or utility layers; every integration point is defined by HTTP contract. The trade-off is that changes to request schemas or orchestration logic cannot be statically checked across service boundaries, so contract tests or OpenAPI validation become the primary guard against drift.

For the complete file listing and inline purposes of `main.py` and the `Dockerfile`, see the **Codebase Guide** entry for `spikes/SHARED-002/services/hub`.

_Domain hint: `API gateway / service orchestration for a journey-processing system (likely agent memory or workflow domain)`_

## Responsibility

Implements the Hub service for the SHARED-002 spike — a FastAPI-based API gateway that receives `JourneyRequest` payloads via HTTP and forwards them to a downstream memory service (configured via environment) using `httpx`. Includes a `Dockerfile` for containerized deployment with Python 3.12 and uvicorn hot-reload. The module is isolated in the dependency graph (no in-repo fan-in or fan-out), suggesting it runs as a standalone service that communicates with peers over the network rather than via code imports.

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
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker container image for the Hub service using Python 3.12. Sets up FastAPI with uvic… | `Docker image with Hub service installed` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI hub service that receives journey requests and forwards them to a… | `app`, `JourneyRequest`, `run_journey` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
