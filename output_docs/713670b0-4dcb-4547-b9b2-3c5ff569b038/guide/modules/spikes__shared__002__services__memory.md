# Module — `spikes/SHARED-002/services/memory`

_Domain hint: `Multi-tenant memory/storage service (likely part of a shared platform spike, SHARED-002)`_

## Responsibility

Provides a standalone containerized memory microservice built with FastAPI that exposes an HTTP endpoint for storing tenant-specific action and payload data in an in-memory database. The module is isolated with no intra-repo dependencies, packaging its own Dockerfile to serve the application via uvicorn on port 8081.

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

See also: [Modules index](index.md) — every module in this run.
