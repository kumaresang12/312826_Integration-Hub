# Module — `spikes/HUB-002/rest-api` (LLD)

The `spikes/HUB-002/rest-api` module implements a standalone FastAPI server that exposes synchronous HTTP endpoints for compiling and executing multi-step journey workflows, serving as a latency baseline against which an MCP server implementation can be measured. Its public surface—`compile_journey`, `execute_journey_background`, `run_journey`, `get_journey_status`, `health_check`, and `root`, plus the `RunJourneyRequest` model—defines a RESTful contract for clients to submit journey definitions, poll execution status, and verify service health. This is an isolated spike module with zero fan-in and zero fan-out; it depends on `schemas` and `session_manager` for data models and state management but does not integrate with the broader codebase.

The module's narrow collaborator set reflects its benchmarking mandate: `schemas` provides the journey definition structure, while `session_manager` handles asynchronous execution state. No other modules depend on this API server, reinforcing its role as a throwaway prototype rather than production infrastructure. The absence of dependents simplifies teardown once latency metrics are captured, though it also means the REST patterns validated here must be re-implemented if they prove valuable.

For the complete file listing—including `server.py`, `requirements.txt`, and the spike's README—consult the Codebase Guide entry for `spikes/HUB-002/rest-api`, which documents the three files comprising this ephemeral experiment.

_Domain hint: `Journey workflow orchestration / API latency benchmarking spike`_

## Responsibility

Provides a standalone FastAPI REST API server used as a baseline for latency comparison against an MCP server implementation. It exposes endpoints to compile journey definitions, asynchronously execute multi-step journey workflows, poll execution status, and perform health checks. This is an isolated spike module (HUB-002) for benchmarking purposes and does not integrate with other modules in the codebase.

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
| `spikes/HUB-002/rest-api/README.md` | Documentation file explaining the Journey REST API server, which is used for latency comparison t… | — |
| `spikes/HUB-002/rest-api/requirements.txt` | This is a Python requirements file that specifies the dependencies needed for a REST API project.… | — |
| `spikes/HUB-002/rest-api/server.py` | Implements a FastAPI REST server for compiling, executing, and monitoring journeys (multi-step wo… | `RunJourneyRequest`, `compile_journey`, `execute_journey_background`, … (+4) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__rest__api.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
