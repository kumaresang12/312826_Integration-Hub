# Module — `spikes/SHARED-002/services/hub`

_Domain hint: `Journey/request orchestration hub in a microservice architecture`_

## Responsibility

Provides a containerized FastAPI-based `hub` service that exposes an HTTP endpoint for receiving journey requests and forwards them to a downstream memory service for storage. The module packages both the application code (`main.py`) and its runtime environment (`Dockerfile`) serving via uvicorn on port 8080. Per the graph block, this module is isolated with no in-repo fan-in or fan-out, so its collaborators are external services (the memory service) reached over HTTP rather than other modules in this codebase.

## Public surface

- `app`
- `run_journey`
- `JourneyRequest`
- `Docker image (port 8080)`

## Collaborators

- `memory service (external, via httpx HTTP calls)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker container image for the hub service using Python 3.12-slim as the base, installi… | `Docker image`, `exposed port 8080` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI-based hub service that receives journey requests via HTTP POST end… | `JourneyRequest`, `run_journey`, `app` |

---

See also: [Modules index](index.md) — every module in this run.
