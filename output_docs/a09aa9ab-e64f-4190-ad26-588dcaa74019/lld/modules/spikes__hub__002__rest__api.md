# Module — `spikes/HUB-002/rest-api` (LLD)

The `spikes/HUB-002/rest-api` module carries a narrow experimental mandate: it provides a standalone FastAPI server that exposes seven endpoints—`compile_journey`, `run_journey`, `execute_journey_background`, `get_journey_status`, `health_check`, `root`, and the `RunJourneyRequest` model—designed to benchmark REST-based latency for journey compilation and asynchronous execution against an RPC alternative. With zero fan-in and zero fan-out, this module sits entirely outside the main dependency graph, signaling that it is a self-contained spike rather than a production-integrated component. It collaborates only with `schemas` and `session_manager`, likely importing domain types and session utilities without contributing to broader system composition.

The public surface is unusually rich for an isolated spike: `execute_journey_background` and `get_journey_status` suggest a background-task polling pattern, while `compile_journey` and `run_journey` offer synchronous alternatives. This layering supports the performance comparison stated in the `README.md`, which frames the module as a latency harness. Readers should note that the absence of dependent modules means no other part of the codebase relies on these endpoints—any insights from HUB-002 will need manual integration into production code paths.

For implementation details, file purposes, and the full listing of `server.py`, `requirements.txt`, and `README.md`, consult the **Codebase Guide** entry for this module.

_Domain hint: `Journey compilation/execution API (performance spike comparing REST vs RPC)`_

## Responsibility

Provides a standalone REST API spike (HUB-002) for the Journey system, exposing FastAPI endpoints to compile and asynchronously execute journeys with status polling. Primarily used as a benchmarking harness to compare REST-based latency against an RPC-based alternative. The module is isolated in the dependency graph, indicating it is a self-contained experimental spike rather than a production-integrated component.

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
| `spikes/HUB-002/rest-api/README.md` | This README documents the Journey REST API spike, which is designed to compare latency between RE… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for the REST API server, including Flask for web framework,… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI-based REST API server for compiling and executing journeys. It pro… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__rest__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
