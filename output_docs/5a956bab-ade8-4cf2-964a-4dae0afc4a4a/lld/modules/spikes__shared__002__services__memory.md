# Module — `spikes/SHARED-002/services/memory` (LLD)

The `spikes/SHARED-002/services/memory` module implements a standalone in-memory storage microservice with zero fan-in and zero fan-out, signaling complete isolation from the rest of the codebase at the static dependency level. It exposes a minimal public surface—`StoreRequest` and `store_memory`—via a FastAPI HTTP endpoint running on uvicorn port 8081, packaged in a Docker container defined by `Dockerfile`. This architecture positions the module as a network-consumed service rather than a library, eliminating compile-time coupling but introducing runtime dependencies that the static graph cannot capture.

The absence of collaborators and dependents confirms that any integration occurs over HTTP, not through Python imports. While this isolation simplifies reasoning about the module in a code review, it also means that discovering which components actually invoke the `/store` endpoint requires runtime tracing or service mesh telemetry rather than dependency traversal. The two-file implementation—`main.py` and `Dockerfile`—keeps the surface area narrow, though the lack of schema validation modules or persistent storage adapters in the file list suggests the service prioritizes simplicity over durability or request validation depth.

For the complete file manifest and line-level details of `main.py` and `Dockerfile`, consult the Codebase Guide entry for `spikes/SHARED-002/services/memory`.

_Domain hint: `Multi-tenant memory/state persistence service`_

## Responsibility

Provides a standalone in-memory storage microservice for tenant-scoped action/payload data, exposed via a FastAPI HTTP endpoint and packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no direct code-level dependencies on other modules in the repo, suggesting it operates as an independent service consumed over the network.

## At a glance

| Dimension | Value |
|---|---|
| Files | 2 |
| Public surface | 2 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `StoreRequest`
- `store_memory`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/memory/Dockerfile` | Dockerfile that builds a Python container image for the memory service. It installs dependencies… | `Docker image with exposed port 8081` |
| `spikes/SHARED-002/services/memory/main.py` | Implements a FastAPI memory storage service that accepts store requests containing tenant ID, act… | `StoreRequest`, `store_memory` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__memory.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
