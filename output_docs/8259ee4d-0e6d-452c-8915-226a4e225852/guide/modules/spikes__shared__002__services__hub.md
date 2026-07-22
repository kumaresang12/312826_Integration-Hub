# Module — `spikes/SHARED-002/services/hub`

_Domain hint: `Microservice orchestration / journey request routing`_

## Responsibility

Provides a containerized FastAPI-based Hub service that acts as an orchestration layer, receiving journey requests from clients and forwarding them via HTTP to a downstream memory service for persistence. Runs as an isolated microservice (per the graph, no in-repo module dependencies) exposing a REST endpoint on port 8000, deployable via the included Dockerfile with uvicorn hot-reload.

## Public surface

- `JourneyRequest`
- `run_journey`

## Collaborators

- `memory service (external HTTP dependency)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/SHARED-002/services/hub/Dockerfile` | Defines a Docker image for the Hub service using Python 3.12 slim base, installing dependencies f… | — |
| `spikes/SHARED-002/services/hub/main.py` | Implements a FastAPI hub service that receives journey requests and forwards them to a memory ser… | `JourneyRequest`, `run_journey` |

---

See also: [Modules index](index.md) — every module in this run.
