# Module — `spikes/HUB-002/rest-api` (LLD)

The `spikes/HUB-002/rest-api` module implements a standalone FastAPI server for compiling and executing journey definitions, deliberately isolated from the broader codebase as an experimental prototype. With zero fan-in and zero fan-out, this spike demonstrates a REST-based alternative to the MCP server pattern explored elsewhere in the repository. It exposes seven endpoints on its public surface—`compile_journey`, `execute_journey_background`, `run_journey`, `get_journey_status`, `health_check`, `root`, and the `RunJourneyRequest` schema—providing both synchronous compilation and asynchronous execution with simulated delay and failure scenarios for testing orchestration resilience.

The module declares two collaborators—`schemas` and `session_manager`—yet no dependency edges appear in the graph, confirming its status as a self-contained experiment rather than an integrated component. The `server.py` entrypoint orchestrates the FastAPI application lifecycle, relying on journey compilation logic and status polling mechanisms that remain encapsulated within the spike boundary. This isolation simplifies rapid iteration on API contract design without propagating breaking changes through dependent modules, though it also means production adoption would require explicit integration work to bridge the gap between this prototype and the session management or schema validation layers used by other journey execution paths.

For a complete file inventory and per-file purpose summaries within this module, consult the **Codebase Guide** entry for `spikes/HUB-002/rest-api`.

_Domain hint: `Journey orchestration / workflow execution API (spike prototype)`_

## Responsibility

Implements a standalone FastAPI-based REST API server spike (HUB-002) for compiling, executing, and monitoring journey definitions. Exposes HTTP endpoints for journey compilation, asynchronous background execution with simulated delays and failures, status polling, and health checks. This module is isolated (no intra-repo graph edges) and serves as an experimental alternative to an MCP server approach for journey operations.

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
| `spikes/HUB-002/rest-api/README.md` | This README documents the Journey REST API server, providing an overview of available endpoints f… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | Specifies Python package dependencies required for the REST API server implementation in the HUB-… | — |
| `spikes/HUB-002/rest-api/server.py` | This file implements a FastAPI REST API server for compiling, executing, and monitoring journey d… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__rest__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
