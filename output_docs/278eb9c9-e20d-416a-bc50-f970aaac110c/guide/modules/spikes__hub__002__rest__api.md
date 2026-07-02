# Module — `spikes/HUB-002/rest-api`

_Domain hint: `Journey orchestration / workflow execution API (spike prototype)`_

## Responsibility

Standalone spike implementing a FastAPI-based REST API for journey compilation, execution, and status monitoring. Exposes endpoints backed by `schemas` and `session_manager` (imported locally within the spike) to compile journeys, kick off asynchronous background executions, poll run status, and report service health. This is an isolated exploratory prototype (no fan-in or fan-out in the module graph), positioned as a REST-based alternative to an MCP server approach for the HUB-002 spike.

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
| `spikes/HUB-002/rest-api/README.md` | Documentation file that describes the Journey REST API project, providing setup instructions, API… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for the REST API server, including FastAPI for the web fram… | — |
| `spikes/HUB-002/rest-api/server.py` | Implements a FastAPI REST server for compiling, executing, and monitoring journeys. It provides e… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
