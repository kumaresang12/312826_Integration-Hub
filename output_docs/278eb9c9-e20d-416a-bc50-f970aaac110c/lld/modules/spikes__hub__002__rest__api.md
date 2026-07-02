# Module — `spikes/HUB-002/rest-api` (LLD)

The `spikes/HUB-002/rest-api` module is a standalone FastAPI prototype exploring a REST-based interface for journey orchestration — compiling workflow definitions, triggering asynchronous executions, and polling run status. Its public surface exports seven symbols: `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, `run_journey`, `get_journey_status`, `health_check`, and `root`, all serving HTTP endpoints rather than programmatic call sites. This module sits in isolation with zero fan-in and zero fan-out in the module graph, reflecting its nature as a throwaway spike that duplicates logic from the main codebase for comparative evaluation against an MCP server design.

The module imports two collaborators — `schemas` and `session_manager` — directly from sibling directories within the spike, bypassing any shared module abstractions in the broader system. Because no other module depends on `spikes/HUB-002/rest-api` and it depends on no modules beyond the spike boundary, coupling analysis is moot; this is pure exploratory code with a self-contained execution story. The side-effect surface is the FastAPI app itself, exposing endpoints that delegate to `session_manager` for background task orchestration and `schemas` for request validation.

For the three files that implement the server, requirements manifest, and README within this directory, consult the **Codebase Guide** entry under the same `spikes/HUB-002/rest-api` path.

_Domain hint: `Journey orchestration / workflow execution API (spike prototype)`_

## Responsibility

Standalone spike implementing a FastAPI-based REST API for journey compilation, execution, and status monitoring. Exposes endpoints backed by `schemas` and `session_manager` (imported locally within the spike) to compile journeys, kick off asynchronous background executions, poll run status, and report service health. This is an isolated exploratory prototype (no fan-in or fan-out in the module graph), positioned as a REST-based alternative to an MCP server approach for the HUB-002 spike.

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
| `spikes/HUB-002/rest-api/README.md` | Documentation file that describes the Journey REST API project, providing setup instructions, API… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies for the REST API server, including FastAPI for the web fram… | — |
| `spikes/HUB-002/rest-api/server.py` | Implements a FastAPI REST server for compiling, executing, and monitoring journeys. It provides e… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__rest__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
