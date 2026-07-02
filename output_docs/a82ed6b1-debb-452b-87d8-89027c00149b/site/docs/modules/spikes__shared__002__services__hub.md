# Module — `spikes/SHARED-002/services/hub`

_Domain hint: `Journey orchestration hub in a microservices architecture (SHARED-002 spike)`_

## Responsibility

Provides the `hub` microservice — a FastAPI application exposing a POST endpoint that receives `JourneyRequest` payloads and orchestrates journeys by forwarding data via `httpx` to a downstream memory service. Packaged as a container via a `Dockerfile` (Python 3.12-slim, uvicorn on port 8080 with hot reload). The dependency graph shows this module as isolated with no in-repo fan-in or fan-out, so it interacts with peer services only over HTTP at runtime.

## Public surface

- `app`
- `JourneyRequest`
- `run_journey`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Dockerfile that defines a containerized environment for the hub service. It uses Python 3.12-slim… | `Docker image for hub service` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI-based hub service that receives journey requests and orchestrates… | `JourneyRequest`, `run_journey`, `app` |

---

See also: [Modules index](index.md) — every module in this run.
