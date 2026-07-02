# Module — `spikes/HUB-002/rest-api`

_Domain hint: `Journey orchestration / API performance benchmarking spike`_

## Responsibility

Implements a standalone spike REST API server (HUB-002) built with FastAPI for compiling and executing journey definitions, exposing endpoints for journey compilation, asynchronous execution with status tracking, and health checks. Its purpose is to benchmark REST API latency against an MCP server implementation for comparison. The module is isolated with no intra-project dependencies, relying only on external libraries (FastAPI, Uvicorn, Pydantic) and local `schemas`/`session_manager` helpers.

## Public surface

- `RunJourneyRequest`
- `compile_journey`
- `run_journey`
- `get_journey_status`
- `health_check`
- `execute_journey_background`
- `root`

## Collaborators

- `schemas`
- `session_manager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/rest-api/README.md` | Documentation file explaining the Journey REST API, which is a spike project for comparing REST A… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for a REST API server project. Declares required libraries… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI REST API server for compiling and executing journey definitions. I… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
