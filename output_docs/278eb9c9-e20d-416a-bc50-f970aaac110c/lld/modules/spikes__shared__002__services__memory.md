# Module — `spikes/SHARED-002/services/memory` (LLD)

The `spikes/SHARED-002/services/memory` module implements a self-contained microservice exposing tenant-scoped in-memory storage over HTTP, with zero fan-in and zero fan-out within the codebase. Its public surface—`app`, `store_memory`, and `StoreRequest`—is consumed over the network rather than through Python imports, explaining the absence of intra-repository collaborators. The `main.py` file wraps a FastAPI application serving a REST endpoint on port 8081, accepting action-payload pairs keyed by tenant ID; the `Dockerfile` packages this as a uvicorn-backed container, reinforcing the service boundary.

Because no modules depend on it by import and it depends on none, this module sits outside the dependency graph as a leaf network service. The isolation simplifies reasoning about its blast radius but also means changes to its HTTP contract require out-of-band coordination with consumers—no static type checker will catch signature drift. The in-memory store design trades off durability for deployment simplicity, appropriate for a spike or ephemeral development workload but likely insufficient for production multi-tenancy without an external persistence layer.

For the files implementing the FastAPI endpoint and container configuration, see the Codebase Guide entry for `spikes/SHARED-002/services/memory`.

_Domain hint: `Tenant-scoped memory/state storage for a multi-tenant agent or action-tracking system`_

## Responsibility

Provides a standalone, tenant-scoped in-memory storage microservice built with FastAPI, exposing a REST endpoint to persist action-payload pairs keyed by tenant ID. Packaged as a Docker container running uvicorn on port 8081. The module is isolated with no inter-module dependencies within the codebase, functioning as a self-contained service (likely consumed over HTTP by other services rather than via imports).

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
| `spikes/SHARED-002/services/memory/Dockerfile` | Defines a Docker container configuration for the memory service. It sets up a Python 3.12-slim en… | `Docker image`, `port 8081` |
| `spikes/SHARED-002/services/memory/main.py` | Implements a FastAPI microservice for storing tenant-scoped memory/action data. Provides a REST e… | `StoreRequest`, `store_memory`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__memory.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
