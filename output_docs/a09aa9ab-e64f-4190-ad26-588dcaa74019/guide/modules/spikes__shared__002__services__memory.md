# Module — `spikes/SHARED-002/services/memory`

_Domain hint: `Multi-tenant memory/state storage microservice`_

## Responsibility

Provides a standalone FastAPI-based memory service, containerized via Docker and served through uvicorn on port 8081, that accepts and stores tenant-scoped actions and payloads in an in-memory database via a REST API. The module is isolated with no intra-repo dependencies, functioning as a self-contained microservice.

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

See also: [Modules index](index.md) — every module in this run.
