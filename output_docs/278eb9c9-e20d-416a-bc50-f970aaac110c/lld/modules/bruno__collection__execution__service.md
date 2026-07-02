# Module — `bruno-collection/Execution Service` (LLD)

The `bruno-collection/Execution Service` directory holds a Bruno API collection that documents and exercises every HTTP endpoint exposed by the Execution Service—a workflow orchestration API supporting agent-based multi-phase journeys with human-in-the-loop controls. With 15 `.bru` files and zero code dependencies on other modules in the graph, this collection functions as both executable integration tests and living API documentation. Its public surface enumerates twelve endpoints across the journey lifecycle: `Create Journey`, `Update Journey`, `Approve Plan`, three streaming execution modes (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), state and payload inspection (`Get Journey State`, `Get Journey Payload`, `Get Step Result`), event streaming (`Stream Journey Events`), runtime input injection (`Send Journey Input`), and graceful termination (`Cancel Journey`).

Because the module has zero fan-in and zero fan-out, no other module depends on these request definitions, and the collection calls only the external Execution Service HTTP API. This isolation simplifies maintenance—the `.bru` files track API contract changes without coupling to internal implementation modules—but also means integration test coverage relies entirely on manual execution or a separate runner consuming this collection. Files like `Execute Full Journey (Stream).bru` and `Execute Single Step (Stream).bru` demonstrate Server-Sent Events streaming semantics, while `Approve Plan.bru` and `Cancel Journey.bru` illustrate the HITL approval gate and cancellation control signals.

For the complete list of `.bru` files and their endpoint mappings, see the **Codebase Guide** entry for `bruno-collection/Execution Service`.

_Domain hint: `Workflow/journey orchestration and execution API testing (agent-based multi-phase workflows with HITL controls)`_

## Responsibility

Provides a Bruno API test collection documenting and exercising the Execution Service's HTTP endpoints. Covers the full journey lifecycle: creation, updating, approval, execution (full journey, single phase, or single step) with Server-Sent Events streaming, state and payload retrieval, step result inspection, Human-in-the-Loop control signals (pause/resume), cancellation, event streaming, and health checks. Serves as both executable API tests and living documentation for the Execution Service; the module is isolated with no code dependencies on other modules in the graph.

## At a glance

| Dimension | Value |
|---|---|
| Files | 15 |
| Public surface | 14 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Create Journey`
- `Update Journey`
- `Approve Plan`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Get Journey Payload`
- `Get Journey State`
- `Get Step Result`
- `Stream Journey Events`
- `Send Journey Input`
- `Cancel Journey`
- `Health Check`
- `journey_id`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/Approve Plan.bru` | Defines an HTTP request configuration for approving a journey plan via POST to the Execution Serv… | `journey_id`, `status` |
| `bruno-collection/Execution Service/Cancel Journey.bru` | This file defines an API endpoint specification for gracefully canceling a running journey execut… | `Cancel Journey` |
| `bruno-collection/Execution Service/Create Journey.bru` | Defines a Bruno API test/request for creating a new journey execution in the Execution Service. I… | `journey_id`, `status`, `created_at` |
| `bruno-collection/Execution Service/Execute Full Journey (Stream).bru` | This file defines a Bruno API test for executing all steps of an approved workflow plan. It strea… | — |
| `bruno-collection/Execution Service/Execute Single Phase (Stream).bru` | This file defines a Bruno API request that executes workflow steps belonging to specified phase(s… | `Execute Single Phase (Stream).bru` |
| `bruno-collection/Execution Service/Execute Single Step (Stream).bru` | This Bruno collection request executes one or more specific steps (selected by ID) from an approv… | `Execute Single Step (Stream)` |
| `bruno-collection/Execution Service/Get Journey Payload.bru` | This Bruno API collection file defines a request to retrieve the complete workflow payload for a… | `Get Journey Payload` |
| `bruno-collection/Execution Service/Get Journey State.bru` | Defines an API request to retrieve the current execution state of a journey, including progress m… | `Get Journey State` |
| `bruno-collection/Execution Service/Get Step Result.bru` | This file defines an API request specification for retrieving execution results and event history… | `Get Step Result` |
| `bruno-collection/Execution Service/Health Check.bru` | Defines an HTTP GET request to check the health status of the execution service at the /health en… | `Health Check request` |
| `bruno-collection/Execution Service/Send Journey Input.bru` | Defines an HTTP POST endpoint for sending control signals (resume/pause) to running journeys in t… | `POST /execution-service/journey-input`, `HTTP 200 response with status/signal/journey_id/step_id` |
| `bruno-collection/Execution Service/Stream Journey Events.bru` | This file defines an HTTP GET endpoint configuration for establishing a Server-Sent Events (SSE)… | `Stream Journey Events`, `SSE event stream`, `step_started`, … (+4) |
| `bruno-collection/Execution Service/Update Journey.bru` | Defines an API endpoint configuration for updating an existing journey workflow by sending a PATC… | `PATCH /journeys/{id}`, `HTTP 200 response`, `journey_id`, … (+1) |
| `bruno-collection/Execution Service/bruno.json` | Defines metadata for the Execution Service collection in Bruno (API testing tool). Specifies coll… | `version`, `name`, `type`, … (+1) |
| `bruno-collection/Execution Service/collection.bru` | Defines collection-level metadata for the Execution Service API collection, specifying the collec… | `name` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
