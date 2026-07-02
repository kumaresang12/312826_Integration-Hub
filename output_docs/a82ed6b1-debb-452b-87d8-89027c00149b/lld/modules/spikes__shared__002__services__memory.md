# Module — `spikes/SHARED-002/services/memory` (LLD)

The `spikes/SHARED-002/services/memory` module delivers a self-contained FastAPI microservice for tenant-scoped memory storage, exposing three public symbols: the `app` instance, the `store_memory` endpoint handler, and the `StoreRequest` model. With zero fan-in and zero fan-out, this is a leaf module in the strictest sense—no other module in the codebase depends on it, and it imports nothing beyond third-party libraries. This isolation reflects its spike origins: a prototype for multi-tenant state management that has not yet been wired into the broader system architecture. The absence of collaborators means integration points (authentication, persistence, observability) remain stubbed or deferred.

The public surface centers on the FastAPI `app` object, which uvicorn mounts on port 8081 inside a Docker container defined by the `Dockerfile`. The `store_memory` function accepts `StoreRequest` payloads and writes them to an ephemeral in-memory dict keyed by tenant ID, making this service stateless across restarts—a reasonable choice for experimentation but a layering smell if production traffic were to depend on it. The lack of dependent modules also signals that no composition root yet orchestrates this service alongside others; deployment would require manual container orchestration or an external manifest not captured here.

For the two files that implement this service—including `main.py`, which holds the endpoint logic—consult the **Codebase Guide** entry for `spikes/SHARED-002/services/memory`.

_Domain hint: `Multi-tenant memory/state storage microservice`_

## Responsibility

Provides a minimal containerized FastAPI microservice for storing tenant-scoped memory/action payloads in an in-memory store. Exposes a REST endpoint on port 8081 via uvicorn, packaged as a Docker image for isolated deployment. Currently operates as a standalone module with no inter-module dependencies within the codebase.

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
- `store_memory`
- `StoreRequest`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/memory/Dockerfile` | Dockerfile that defines a containerized environment for the memory service. It sets up a Python 3… | `Docker image for memory service`, `port 8081` |
| `spikes/SHARED-002/services/memory/main.py` | Implements a minimal FastAPI service for storing memory/action data per tenant. Provides a REST e… | `StoreRequest`, `store_memory`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__memory.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
