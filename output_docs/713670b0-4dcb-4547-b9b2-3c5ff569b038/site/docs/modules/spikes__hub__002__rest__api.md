# Module — `spikes/HUB-002/rest-api`

_Domain hint: `Journey orchestration / workflow execution API (spike prototype)`_

## Responsibility

Implements a standalone FastAPI-based REST API server spike (HUB-002) for compiling, executing, and monitoring journey definitions. Exposes HTTP endpoints for journey compilation, asynchronous background execution with simulated delays and failures, status polling, and health checks. This module is isolated (no intra-repo graph edges) and serves as an experimental alternative to an MCP server approach for journey operations.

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
| `spikes/HUB-002/rest-api/README.md` | This README documents the Journey REST API server, providing an overview of available endpoints f… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies required for the REST API server implementation in the HUB-… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI REST API server for compiling, executing, and monitoring journey d… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |

---

See also: [Modules index](index.md) — every module in this run.
