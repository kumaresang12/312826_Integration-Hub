# Module — `spikes/HUB-002/rest-api`

_Domain hint: `Journey compilation and execution orchestration (REST API benchmark spike vs. MCP)`_

## Responsibility

Implements a standalone FastAPI-based REST API server for the HUB-002 spike, exposing endpoints to compile journey definitions and run/monitor their asynchronous execution. It exists as a latency benchmark counterpart to an MCP server implementation, sharing components like `schemas` and `session_manager` with the MCP variant. The module is isolated in the dependency graph, indicating it's a self-contained spike/prototype rather than a component consumed by other modules.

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
| `spikes/HUB-002/rest-api/README.md` | Documentation file describing a REST API server implementation designed to compare latency agains… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for a REST API project, requiring fastapi, uvicorn, pydanti… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI REST API server for compiling and executing journey definitions. I… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
