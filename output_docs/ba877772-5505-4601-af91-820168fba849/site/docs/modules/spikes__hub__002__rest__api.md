# Module — `spikes/HUB-002/rest-api`

_Domain hint: `Journey workflow orchestration / API latency benchmarking spike`_

## Responsibility

Provides a standalone FastAPI REST API server used as a baseline for latency comparison against an MCP server implementation. It exposes endpoints to compile journey definitions, asynchronously execute multi-step journey workflows, poll execution status, and perform health checks. This is an isolated spike module (HUB-002) for benchmarking purposes and does not integrate with other modules in the codebase.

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
| `spikes/HUB-002/rest-api/README.md` | Documentation file explaining the Journey REST API server, which is used for latency comparison t… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | This is a Python requirements file that specifies the dependencies needed for a REST API project.… | — |
| `spikes/HUB-002/rest-api/server.py` | Implements a FastAPI REST server for compiling, executing, and monitoring journeys (multi-step wo… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
