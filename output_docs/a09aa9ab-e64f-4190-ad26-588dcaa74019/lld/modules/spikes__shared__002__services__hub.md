# Module — `spikes/SHARED-002/services/hub` (LLD)

The `spikes/SHARED-002/services/hub` module implements a minimal API gateway that receives journey orchestration requests and forwards them to an external memory service over HTTP. With zero in-repo fan-in and zero fan-out, it sits in isolation—a composition root for the SHARED-002 spike that binds no shared libraries and delegates all persistence to network collaborators. Its public surface exports `app` (the FastAPI instance), `JourneyRequest` (the inbound payload schema), and `run_journey` (the POST endpoint handler), making it straightforward to mount or test in isolation.

Because the module has no dependency modules and no dependent modules within the repository, any coupling lives entirely at the network boundary. The `main.py` file wraps `httpx` calls to the memory service, and the `Dockerfile` packages the runtime (Python 3.12 slim, uvicorn with hot reload) for container deployment. This design trades compile-time dependency checks for operational simplicity during early prototyping, though it also means versioning and schema drift between hub and memory service must be managed out-of-band.

For a file-level breakdown—including the FastAPI route definitions and container build steps—consult the **Codebase Guide** entry for `spikes/SHARED-002/services/hub`.

_Domain hint: `Journey orchestration hub / API gateway for a multi-service memory-storage spike`_

## Responsibility

Defines the Hub microservice for a SHARED-002 spike: a small FastAPI application (`main.py`) exposing a POST endpoint (`run_journey`) that accepts a `JourneyRequest` payload and forwards it via `httpx` to a downstream memory service for persistence. Packaged as a container via the `Dockerfile` (Python 3.12 slim base) running under uvicorn with hot reload for development. The module is isolated in the dependency graph — it has no in-repo fan-in or fan-out and communicates with peer services strictly over HTTP.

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
- `JourneyRequest`
- `run_journey`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Dockerfile that defines a container image for the Hub service. It uses Python 3.12 as the base, i… | `Docker container image for Hub service` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI service that acts as a hub for journey requests. It receives journ… | `app`, `JourneyRequest`, `run_journey` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__hub.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
