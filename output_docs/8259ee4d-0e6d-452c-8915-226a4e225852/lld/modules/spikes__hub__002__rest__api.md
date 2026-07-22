# Module — `spikes/HUB-002/rest-api` (LLD)

The `spikes/HUB-002/rest-api` module implements a standalone FastAPI server that compiles and executes journey definitions, serving as a latency benchmark counterpart to an MCP-based implementation within the same spike. Its public surface includes seven symbols—`compile_journey`, `execute_journey_background`, `run_journey`, `get_journey_status`, `health_check`, `root`, and the `RunJourneyRequest` data model—covering both synchronous compilation and asynchronous execution workflows. The module collaborates with `schemas` for shared data contracts and `session_manager` for orchestrating stateful execution, but remains entirely isolated in the dependency graph with zero fan-in and zero fan-out, confirming its role as a self-contained prototype rather than a reusable component.

This isolation is deliberate: the spike exists to measure REST endpoint latency characteristics without entanglement in the broader system's architecture. No other modules consume its endpoints, and it does not extend or integrate with production layers. The three files inside—`server.py`, `requirements.txt`, and `README.md`—contain all implementation, packaging metadata, and benchmark context, making the module trivially portable or disposable once the spike concludes.

For the complete file inventory and per-file purposes, consult the **Codebase Guide** entry for `spikes/HUB-002/rest-api`, which enumerates every asset in the module directory.

_Domain hint: `Journey compilation and execution orchestration (REST API benchmark spike vs. MCP)`_

## Responsibility

Implements a standalone FastAPI-based REST API server for the HUB-002 spike, exposing endpoints to compile journey definitions and run/monitor their asynchronous execution. It exists as a latency benchmark counterpart to an MCP server implementation, sharing components like `schemas` and `session_manager` with the MCP variant. The module is isolated in the dependency graph, indicating it's a self-contained spike/prototype rather than a component consumed by other modules.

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
- `execute_journey_background`
- `run_journey`
- `get_journey_status`
- `health_check`
- `root`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/rest-api/README.md` | Documentation file describing a REST API server implementation designed to compare latency agains… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for a REST API project, requiring fastapi, uvicorn, pydanti… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI REST API server for compiling and executing journey definitions. I… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__rest__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
