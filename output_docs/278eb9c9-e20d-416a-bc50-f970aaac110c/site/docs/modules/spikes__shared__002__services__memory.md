# Module — `spikes/SHARED-002/services/memory`

_Domain hint: `Tenant-scoped memory/state storage for a multi-tenant agent or action-tracking system`_

## Responsibility

Provides a standalone, tenant-scoped in-memory storage microservice built with FastAPI, exposing a REST endpoint to persist action-payload pairs keyed by tenant ID. Packaged as a Docker container running uvicorn on port 8081. The module is isolated with no inter-module dependencies within the codebase, functioning as a self-contained service (likely consumed over HTTP by other services rather than via imports).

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

See also: [Modules index](index.md) — every module in this run.
