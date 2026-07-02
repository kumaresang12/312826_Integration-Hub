# Module — `bruno-collection/Execution Service` (LLD)

The `bruno-collection/Execution Service` directory contains a Bruno API collection that serves as a manual testing harness and living documentation for the Execution Service HTTP API. This module is a pure client-side artifact with zero fan-in and zero fan-out—it does not participate in the code dependency graph and exists solely to exercise the backend endpoints from a developer workstation or CI pipeline. Its public surface comprises twelve discrete request definitions spanning the entire journey lifecycle: `Create Journey`, `Approve Plan`, `Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`, `Cancel Journey`, `Send Journey Input`, `Get Journey Payload`, `Get Journey State`, `Get Step Result`, `Stream Journey Events`, and `Health Check`.

Each `.bru` file encapsulates an HTTP method, URL template, headers, and sample body for one API operation. The three streaming execution requests (`Execute Full Journey (Stream).bru`, `Execute Single Phase (Stream).bru`, `Execute Single Step (Stream).bru`) exercise server-sent event endpoints at different granularities, while the state and result retrieval operations (`Get Journey State`, `Get Step Result`, `Get Journey Payload`) provide observability into in-flight or completed journeys. The isolation of this module means changes to the Execution Service backend contract will surface here as failing requests, making the collection a first-line integration test suite.

For the full file manifest and per-request purpose statements, consult the **Codebase Guide** entry for `bruno-collection/Execution Service`, which enumerates all fifteen `.bru` files and their roles in the test suite.

_Domain hint: `Workflow/journey execution and orchestration (API testing collection)`_

## Responsibility

Provides a Bruno API collection for manually testing and documenting the Execution Service HTTP API. It groups requests covering the full journey lifecycle: creation and update of journeys (`Create Journey`, `Update Journey`), plan approval (`Approve Plan`), execution at various granularities with SSE streaming (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), observability (`Get Journey Payload`, `Get Journey State`, `Get Step Result`, `Stream Journey Events`), and `Health Check`. The module is isolated (no code-level fan-in/out) and functions purely as a client-side testing artifact for the Execution Service backend.

## At a glance

| Dimension | Value |
|---|---|
| Files | 15 |
| Public surface | 15 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Approve Plan`
- `Cancel Journey`
- `Create Journey`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Get Journey Payload`
- `Get Journey State`
- `Get Step Result`
- `Health Check`
- `Send Journey Input`
- `Stream Journey Events`
- `Update Journey`
- `collection.bru`
- `bruno.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/Approve Plan.bru` | Defines an HTTP POST request endpoint configuration for approving a journey plan in the Execution… | `Approve Plan` |
| `bruno-collection/Execution Service/Cancel Journey.bru` | This file defines an API request to cancel a running journey execution. It allows currently runni… | `Cancel Journey` |
| `bruno-collection/Execution Service/Create Journey.bru` | Defines an API request configuration for creating a new journey execution with phases and steps i… | `Create Journey` |
| `bruno-collection/Execution Service/Execute Full Journey (Stream).bru` | This Bruno API request file defines an endpoint to execute a complete approved workflow journey w… | `Execute Full Journey (Stream)` |
| `bruno-collection/Execution Service/Execute Single Phase (Stream).bru` | This file defines an API request specification for executing steps belonging to a specific phase… | `Execute Single Phase (Stream)` |
| `bruno-collection/Execution Service/Execute Single Step (Stream).bru` | This file defines a Bruno API collection request for executing one or more specific steps from an… | `Execute Single Step (Stream)` |
| `bruno-collection/Execution Service/Get Journey Payload.bru` | This file defines an API request to retrieve the complete workflow payload (phases and steps) tha… | `Get Journey Payload` |
| `bruno-collection/Execution Service/Get Journey State.bru` | This file defines an API request to retrieve the current execution state of a journey, including… | `Get Journey State` |
| `bruno-collection/Execution Service/Get Step Result.bru` | This file defines an API endpoint configuration for retrieving execution results and events for a… | `Get Step Result` |
| `bruno-collection/Execution Service/Health Check.bru` | Defines a health check HTTP endpoint configuration for the Execution Service, verifying service a… | `Health Check.bru` |
| `bruno-collection/Execution Service/Send Journey Input.bru` | This file defines an HTTP POST request configuration for the Execution Service API that sends con… | `Send Journey Input` |
| `bruno-collection/Execution Service/Stream Journey Events.bru` | Defines an HTTP GET request configuration for establishing a Server-Sent Events (SSE) stream that… | `Stream Journey Events` |
| `bruno-collection/Execution Service/Update Journey.bru` | This file defines an API request specification for updating an existing journey workflow by modif… | `Update Journey HTTP request specification` |
| `bruno-collection/Execution Service/bruno.json` | Defines metadata configuration for the Execution Service Bruno API collection, specifying the col… | `Collection configuration` |
| `bruno-collection/Execution Service/collection.bru` | Defines the top-level metadata and configuration for the 'Execution Service' Bruno API collection… | `Execution Service` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
