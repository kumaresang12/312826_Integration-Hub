# Module — `spikes/SHARED-002/services/hub` (LLD)

The `spikes/SHARED-002/services/hub` module implements an isolated FastAPI gateway service that accepts journey requests and proxies them over HTTP to a downstream memory service. With zero in-repo fan-in and zero fan-out—an unusual topology for a microservice spike—this module demonstrates complete architectural independence: it imports no other modules from the codebase and no modules import it. The public surface exports `app`, `run_journey`, and `JourneyRequest`, all defined in `main.py`, though the absence of internal dependents suggests these symbols serve primarily as entry points for the FastAPI framework and the uvicorn runtime rather than as a reusable library.

The sole collaborator listed is the memory service, reached via runtime HTTP rather than compile-time import, reinforcing the service boundary. The `Dockerfile` packages the service into a container running Python 3.12 with uvicorn hot-reload, making this module deployable as a standalone unit. This isolation carries an implication for code navigation: engineers expecting to trace request flows through static imports will find no such paths—integration points exist only in the HTTP client code within `main.py`.

For the two files constituting this module and their line-level purposes, consult the **Codebase Guide** entry for `spikes/SHARED-002/services/hub`.

_Domain hint: `API gateway / journey orchestration microservice`_

## Responsibility

Provides the Hub FastAPI service that acts as an API gateway/orchestrator for journey requests, forwarding them via HTTP to a downstream memory service. Packaged as a Docker container running uvicorn with hot-reload for development. This module is currently isolated in the dependency graph (no in-repo fan-in or fan-out), interacting with other services only over HTTP at runtime.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 3 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `app`
- `run_journey`
- `JourneyRequest`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker container image for the Hub service, which runs a Python 3.12 FastAPI applicatio… | — |
| `spikes/SHARED-002/services/hub/main.py` | Implements a FastAPI hub service that receives journey requests and forwards them to a memory ser… | `JourneyRequest`, `run_journey`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
