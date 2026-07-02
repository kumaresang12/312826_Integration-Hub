# Module — `spikes/HUB-002/rest-api` (LLD)

The `spikes/HUB-002/rest-api` module is a self-contained FastAPI server built to benchmark REST API latency for journey orchestration workflows, positioned outside the main codebase as an experimental comparison against an MCP server alternative. It exposes a seven-symbol public surface—`compile_journey`, `run_journey`, `get_journey_status`, `health_check`, `execute_journey_background`, `root`, and the `RunJourneyRequest` model—sufficient to support synchronous compilation, asynchronous execution with status polling, and liveness checks. With zero fan-in and zero fan-out within the project, the module exhibits complete isolation from other components: its two collaborators, `schemas` and `session_manager`, are local helpers rather than shared codebase dependencies, and it leans entirely on external libraries (FastAPI, Uvicorn, Pydantic) for its HTTP and validation stack.

This isolation reflects the spike's narrow mandate: evaluate API performance without entangling production modules or introducing coupling that would persist beyond the experiment. The absence of dependent modules means no code in the wider system consumes these endpoints programmatically; the API is exercised by external clients or benchmark tooling. The `server.py` file consolidates endpoint definitions, background task orchestration, and routing, keeping the implementation straightforward for teardown or migration decisions once latency metrics are gathered.

For a file-level breakdown of `server.py`, `requirements.txt`, and `README.md`, see the Codebase Guide entry for `spikes/HUB-002/rest-api`, which enumerates all three artifacts and their individual purposes within this benchmarking spike.

_Domain hint: `Journey orchestration / API performance benchmarking spike`_

## Responsibility

Implements a standalone spike REST API server (HUB-002) built with FastAPI for compiling and executing journey definitions, exposing endpoints for journey compilation, asynchronous execution with status tracking, and health checks. Its purpose is to benchmark REST API latency against an MCP server implementation for comparison. The module is isolated with no intra-project dependencies, relying only on external libraries (FastAPI, Uvicorn, Pydantic) and local `schemas`/`session_manager` helpers.

## At a glance

| Dimension | Value |
|---|---|
| Files | 3 |
| Public surface | 7 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `RunJourneyRequest`
- `compile_journey`
- `run_journey`
- `get_journey_status`
- `health_check`
- `execute_journey_background`
- `root`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/rest-api/README.md` | Documentation file explaining the Journey REST API, which is a spike project for comparing REST A… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for a REST API server project. Declares required libraries… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI REST API server for compiling and executing journey definitions. I… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__rest__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
