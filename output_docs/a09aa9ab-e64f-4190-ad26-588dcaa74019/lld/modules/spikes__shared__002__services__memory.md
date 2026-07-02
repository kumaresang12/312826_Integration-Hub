# Module — `spikes/SHARED-002/services/memory` (LLD)

The `spikes/SHARED-002/services/memory` module implements a standalone FastAPI microservice with zero fan-in and zero fan-out, positioning it as a completely isolated component within the repository. Its public surface—`app`, `store_memory`, and `StoreRequest`—exposes a REST endpoint for tenant-scoped action storage backed by an ephemeral in-memory database, containerized via Docker and served on port 8081 through uvicorn. This absence of collaborators signals that the module operates as an experimental or spike deployment, likely intended for local prototyping or demonstration scenarios where inter-service HTTP communication replaces direct code-level coupling.

The lack of dependency and dependent modules confirms that `memory` functions outside the repository's primary dependency graph, making it a true leaf service in both the inbound and outbound sense. While this isolation simplifies reasoning about side-effect surfaces and deployment boundaries, it also means any integration with sibling modules would occur through network calls rather than shared abstractions, introducing runtime coupling that static analysis cannot observe. The two-file structure—`main.py` implementing the FastAPI logic and `Dockerfile` packaging the runtime—keeps the module compact and self-documenting.

For a detailed file-level breakdown and individual component purposes within this module, consult the Codebase Guide entry for `spikes/SHARED-002/services/memory`.

_Domain hint: `Multi-tenant memory/state storage microservice`_

## Responsibility

Provides a standalone FastAPI-based memory service, containerized via Docker and served through uvicorn on port 8081, that accepts and stores tenant-scoped actions and payloads in an in-memory database via a REST API. The module is isolated with no intra-repo dependencies, functioning as a self-contained microservice.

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
| `spikes/SHARED-002/services/memory/Dockerfile` | This Dockerfile defines a container image for the memory service, using Python 3.12 as the base,… | — |
| `spikes/SHARED-002/services/memory/main.py` | Implements a FastAPI-based memory service that stores tenant-specific actions and payloads in an… | `StoreRequest`, `store_memory`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__memory.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
