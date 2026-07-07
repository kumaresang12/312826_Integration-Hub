# Module — `spikes/SHARED-002/services/memory` (LLD)

The `spikes/SHARED-002/services/memory` module implements a tenant-scoped in-memory storage microservice with zero fan-in and zero fan-out, confirming its role as an isolated spike prototype rather than a reusable library. It exposes a three-symbol public surface—`app`, `StoreRequest`, and `store_memory`—that together define a FastAPI application accepting tenant-keyed action payloads over REST and persisting them in a process-local dictionary. The module ships with its own `Dockerfile` targeting uvicorn on port 8081, reinforcing that external clients invoke it over HTTP rather than through in-process imports.

This isolation trades compile-time type safety for operational independence: the repository graph shows no dependent modules consuming `store_memory` or `StoreRequest` directly, yet any service with network access can POST JSON to the `/store` endpoint. The lack of collaborators signals that tenant data lives entirely within the container's memory, with no persistence layer, message queue, or shared state—a pragmatic simplification for a spike but a constraint that would surface immediately under load testing or during a transition to production multi-instance deployment.

For the file-level manifest and architectural context explaining how `main.py` and the `Dockerfile` work together, see the Codebase Guide entry for `spikes/SHARED-002/services/memory`.

_Domain hint: `Multi-tenant memory/state storage for agent or action-based systems (spike prototype)`_

## Responsibility

Provides a standalone in-memory storage microservice built with FastAPI, exposing a REST endpoint that accepts tenant-scoped action payloads and persists them in a process-local dictionary keyed by tenant ID and action name. Packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no intra-repo dependencies or consumers, suggesting it functions as a self-contained spike/prototype service likely invoked over HTTP by external clients.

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
- `StoreRequest`
- `store_memory`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/memory/Dockerfile` | Defines a Docker container image for the memory service. It sets up a Python 3.12 environment, in… | `port 8081`, `uvicorn server` |
| `spikes/SHARED-002/services/memory/main.py` | Implements a FastAPI service that provides a REST endpoint for storing memory/action data. The se… | `StoreRequest`, `store_memory`, `app` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__shared__002__services__memory.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
