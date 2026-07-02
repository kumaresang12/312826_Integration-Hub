# Module — `spikes/SHARED-002/services/memory`

_Domain hint: `Multi-tenant memory/state storage microservice`_

## Responsibility

Provides a minimal containerized FastAPI microservice for storing tenant-scoped memory/action payloads in an in-memory store. Exposes a REST endpoint on port 8081 via uvicorn, packaged as a Docker image for isolated deployment. Currently operates as a standalone module with no inter-module dependencies within the codebase.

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

See also: [Modules index](index.md) — every module in this run.
