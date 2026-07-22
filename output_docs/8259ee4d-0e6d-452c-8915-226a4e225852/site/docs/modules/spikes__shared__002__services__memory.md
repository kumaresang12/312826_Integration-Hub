# Module — `spikes/SHARED-002/services/memory`

_Domain hint: `Multi-tenant memory/state storage for agent or action-based systems (spike prototype)`_

## Responsibility

Provides a standalone in-memory storage microservice built with FastAPI, exposing a REST endpoint that accepts tenant-scoped action payloads and persists them in a process-local dictionary keyed by tenant ID and action name. Packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no intra-repo dependencies or consumers, suggesting it functions as a self-contained spike/prototype service likely invoked over HTTP by external clients.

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

See also: [Modules index](index.md) — every module in this run.
