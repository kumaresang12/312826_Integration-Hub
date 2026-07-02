# Module — `spikes/HUB-002/rest-api`

_Domain hint: `Journey compilation/execution API (performance spike comparing REST vs RPC)`_

## Responsibility

Provides a standalone REST API spike (HUB-002) for the Journey system, exposing FastAPI endpoints to compile and asynchronously execute journeys with status polling. Primarily used as a benchmarking harness to compare REST-based latency against an RPC-based alternative. The module is isolated in the dependency graph, indicating it is a self-contained experimental spike rather than a production-integrated component.

## Public surface

- `RunJourneyRequest`
- `compile_journey`
- `execute_journey_background`
- `run_journey`
- `get_journey_status`
- `health_check`
- `root`

## Collaborators

- `schemas`
- `session_manager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/rest-api/README.md` | This README documents the Journey REST API spike, which is designed to compare latency between RE… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for the REST API server, including Flask for web framework,… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI-based REST API server for compiling and executing journeys. It pro… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
