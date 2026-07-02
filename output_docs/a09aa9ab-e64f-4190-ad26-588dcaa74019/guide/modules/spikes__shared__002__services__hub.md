# Module — `spikes/SHARED-002/services/hub`

_Domain hint: `Journey orchestration hub / API gateway for a multi-service memory-storage spike`_

## Responsibility

Defines the Hub microservice for a SHARED-002 spike: a small FastAPI application (`main.py`) exposing a POST endpoint (`run_journey`) that accepts a `JourneyRequest` payload and forwards it via `httpx` to a downstream memory service for persistence. Packaged as a container via the `Dockerfile` (Python 3.12 slim base) running under uvicorn with hot reload for development. The module is isolated in the dependency graph — it has no in-repo fan-in or fan-out and communicates with peer services strictly over HTTP.

## Public surface

- `app`
- `JourneyRequest`
- `run_journey`

## Collaborators

- `memory service (external, over HTTP)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Dockerfile that defines a container image for the Hub service. It uses Python 3.12 as the base, i… | `Docker container image for Hub service` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI service that acts as a hub for journey requests. It receives journ… | `app`, `JourneyRequest`, `run_journey` |

---

See also: [Modules index](index.md) — every module in this run.
