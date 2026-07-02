# Module — `spikes/SHARED-002/services/memory`

_Domain hint: `Multi-tenant memory/state persistence service`_

## Responsibility

Provides a standalone in-memory storage microservice for tenant-scoped action/payload data, exposed via a FastAPI HTTP endpoint and packaged as a Docker container running uvicorn on port 8081. The graph indicates this module is isolated with no direct code-level dependencies on other modules in the repo, suggesting it operates as an independent service consumed over the network.

## Public surface

- `StoreRequest`
- `store_memory`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/memory/Dockerfile` | Dockerfile that builds a Python container image for the memory service. It installs dependencies… | `Docker image with exposed port 8081` |
| `spikes/SHARED-002/services/memory/main.py` | Implements a FastAPI memory storage service that accepts store requests containing tenant ID, act… | `StoreRequest`, `store_memory` |

---

See also: [Modules index](index.md) — every module in this run.
