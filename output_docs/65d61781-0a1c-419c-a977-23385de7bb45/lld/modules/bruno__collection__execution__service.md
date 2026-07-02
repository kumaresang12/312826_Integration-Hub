# Module — `bruno-collection/Execution Service` (LLD)

The `bruno-collection/Execution Service` directory holds a Bruno API collection that documents and tests the Execution Service's HTTP interface for managing journey workflows. Its public surface exposes thirteen endpoints covering the complete journey lifecycle: creation and updates (`Create Journey`, `Update Journey`), plan approval (`Approve Plan`), three levels of streaming execution granularity (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), and observability queries (`Get Journey State`, `Get Step Result`, `Stream Journey Events`). Each `.bru` file in the collection is a self-contained request specification that can be executed against a running backend or serve as living documentation for client integration.

This module has zero fan-in and zero fan-out — it depends on no other modules and no module depends on it. That isolation is intentional: Bruno collections are testing and documentation artifacts rather than runtime code, so the absence of collaborators reflects their role as external observers of the system under test. The collection targets the Execution Service backend exclusively, exercising endpoints for SSE-based streaming execution at multiple levels of granularity (full journey, single phase, single step) alongside synchronous CRUD and control operations.

For a complete file listing and individual `.bru` request details, consult the **Codebase Guide** entry for `bruno-collection/Execution Service`.

_Domain hint: `Workflow/journey execution orchestration API testing`_

## Responsibility

Bruno API collection that documents and tests the Execution Service HTTP API for managing journey workflows. It defines requests for the full journey lifecycle — creating, updating, and retrieving journeys (`Create Journey`, `Update Journey`, `Get Journey Payload`), plan approval (`Approve Plan`), execution with SSE streaming at full-journey/phase/step granularity (`Execute Full Journey (Stream)`, `Execute Single Phase (Stream)`, `Execute Single Step (Stream)`), runtime control (`Cancel Journey`, `Send Journey Input`), and observability endpoints (`Get Journey State`, `Get Step Result`, `Stream Journey Events`, `Health Check`). The module is isolated in the dependency graph and serves as a standalone testing/documentation artifact for the Execution Service backend.

## At a glance

| Dimension | Value |
|---|---|
| Files | 15 |
| Public surface | 13 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Create Journey`
- `Update Journey`
- `Approve Plan`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Cancel Journey`
- `Send Journey Input`
- `Get Journey Payload`
- `Get Journey State`
- `Get Step Result`
- `Stream Journey Events`
- `Health Check`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/Approve Plan.bru` | Defines a Bruno HTTP test request for approving a journey plan via POST to the plan approval endp… | — |
| `bruno-collection/Execution Service/Cancel Journey.bru` | This file defines an API request specification for gracefully canceling a running journey executi… | `Cancel Journey` |
| `bruno-collection/Execution Service/Create Journey.bru` | Defines an API request configuration for creating a new journey execution with phases and steps i… | `Create Journey` |
| `bruno-collection/Execution Service/Execute Full Journey (Stream).bru` | Defines an API request specification for executing an approved workflow plan end-to-end with real… | `Execute Full Journey (Stream)` |
| `bruno-collection/Execution Service/Execute Single Phase (Stream).bru` | This file defines an API request configuration for executing a single phase of a journey with Ser… | `Execute Single Phase (Stream)` |
| `bruno-collection/Execution Service/Execute Single Step (Stream).bru` | This Bruno API collection file defines an HTTP endpoint for executing specific steps from an appr… | `Execute Single Step (Stream)` |
| `bruno-collection/Execution Service/Get Journey Payload.bru` | This file defines a Bruno API collection request for retrieving a journey's execution payload fro… | `Get Journey Payload` |
| `bruno-collection/Execution Service/Get Journey State.bru` | This file defines an API request specification for retrieving the current execution state of a jo… | `Get Journey State` |
| `bruno-collection/Execution Service/Get Step Result.bru` | This file defines an API request to retrieve the execution result of a specific step within a jou… | `Get Step Result` |
| `bruno-collection/Execution Service/Health Check.bru` | This file defines a health check endpoint for the execution-service that verifies service status… | `HTTP 200 status`, `service health status JSON` |
| `bruno-collection/Execution Service/Send Journey Input.bru` | Defines an API request specification for sending input signals (resume/pause) to a running journe… | `Send Journey Input` |
| `bruno-collection/Execution Service/Stream Journey Events.bru` | Defines an API request configuration for establishing a Server-Sent Events (SSE) connection to st… | `Stream Journey Events SSE endpoint` |
| `bruno-collection/Execution Service/Update Journey.bru` | Defines an API endpoint test/configuration for updating an existing journey workflow. This file s… | `Update Journey endpoint configuration` |
| `bruno-collection/Execution Service/bruno.json` | Defines the Bruno API collection metadata for the Execution Service, specifying collection proper… | `Execution Service collection configuration` |
| `bruno-collection/Execution Service/collection.bru` | Bruno collection configuration file that defines metadata for the 'Execution Service' API collect… | `Execution Service` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
