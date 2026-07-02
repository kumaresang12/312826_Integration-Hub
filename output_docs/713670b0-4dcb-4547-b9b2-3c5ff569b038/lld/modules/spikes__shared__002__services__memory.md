# Module — `spikes/SHARED-002/services/memory` (LLD)

The `spikes/SHARED-002/services/memory` module implements a standalone, containerized microservice with zero fan-in and zero fan-out, making it a fully isolated leaf module within the spike. Its public surface exports `app`, `store_memory`, and `StoreRequest`, indicating a FastAPI application object, a storage function, and a request model that together expose an HTTP endpoint for persisting tenant-specific action and payload data into an in-memory data structure. The module's responsibility is tightly scoped: it provides a single-purpose memory service that runs on port 8081 via uvicorn, packaged with its own Dockerfile for container deployment.

Because this module has no collaborators and no dependency modules, it carries no coupling to the rest of the codebase—an intentional design for spike isolation. The absence of dependent modules confirms that no other part of the system currently consumes this service programmatically; HTTP clients outside the repository boundary are the expected consumers. This independence simplifies reasoning about side-effect surface and change propagation: modifications here affect only the service's own contract and container image.

For the full file listing and per-file purpose statements inside `spikes/SHARED-002/services/memory`, consult the Codebase Guide entry for this module.

_Domain hint: `Multi-tenant memory/storage service (likely part of a shared platform spike, SHARED-002)`_

## Responsibility

Provides a standalone containerized memory microservice built with FastAPI that exposes an HTTP endpoint for storing tenant-specific action and payload data in an in-memory database. The module is isolated with no intra-repo dependencies, packaging its own Dockerfile to serve the application via uvicorn on port 8081.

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
| `spikes/SHARED-002/services/memory/Dockerfile` | Dockerfile that builds a containerized Python 3.12 environment for the memory service, installs P… | `Docker container image` |
| `spikes/SHARED-002/services/memory/main.py` | Implements a FastAPI-based memory service that provides an HTTP endpoint for storing tenant-speci… | `StoreRequest`, `store_memory`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__memory.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
