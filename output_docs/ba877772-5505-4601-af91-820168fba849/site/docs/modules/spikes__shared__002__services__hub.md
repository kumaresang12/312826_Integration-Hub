# Module — `spikes/SHARED-002/services/hub`

_Domain hint: `API gateway / service orchestration for a journey-processing system (likely agent memory or workflow domain)`_

## Responsibility

Implements the Hub service for the SHARED-002 spike — a FastAPI-based API gateway that receives `JourneyRequest` payloads via HTTP and forwards them to a downstream memory service (configured via environment) using `httpx`. Includes a `Dockerfile` for containerized deployment with Python 3.12 and uvicorn hot-reload. The module is isolated in the dependency graph (no in-repo fan-in or fan-out), suggesting it runs as a standalone service that communicates with peers over the network rather than via code imports.

## Public surface

- `app`
- `JourneyRequest`
- `run_journey`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker container image for the Hub service using Python 3.12. Sets up FastAPI with uvic… | `Docker image with Hub service installed` |
| `spikes/SHARED-002/services/hub/main.py` | This file implements a FastAPI hub service that receives journey requests and forwards them to a… | `app`, `JourneyRequest`, `run_journey` |

---

See also: [Modules index](index.md) — every module in this run.
