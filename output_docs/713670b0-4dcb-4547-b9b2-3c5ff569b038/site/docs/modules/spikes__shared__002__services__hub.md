# Module — `spikes/SHARED-002/services/hub`

_Domain hint: `API gateway / journey orchestration microservice`_

## Responsibility

Provides the Hub FastAPI service that acts as an API gateway/orchestrator for journey requests, forwarding them via HTTP to a downstream memory service. Packaged as a Docker container running uvicorn with hot-reload for development. This module is currently isolated in the dependency graph (no in-repo fan-in or fan-out), interacting with other services only over HTTP at runtime.

## Public surface

- `app`
- `run_journey`
- `JourneyRequest`

## Collaborators

- `memory service (runtime HTTP dependency, not an in-repo import)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker container image for the Hub service, which runs a Python 3.12 FastAPI applicatio… | — |
| `spikes/SHARED-002/services/hub/main.py` | Implements a FastAPI hub service that receives journey requests and forwards them to a memory ser… | `JourneyRequest`, `run_journey`, `app` |

---

See also: [Modules index](index.md) — every module in this run.
