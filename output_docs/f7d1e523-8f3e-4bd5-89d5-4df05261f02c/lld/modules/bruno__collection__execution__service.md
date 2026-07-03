# Module — `bruno-collection/Execution Service` (LLD)

The `bruno-collection/Execution Service` module houses an isolated Bruno API client collection with no code-level dependencies or dependents (fan-in 0, fan-out 0), serving purely as developer tooling and executable documentation for the Execution Service's HTTP interface. Its 12 exported request definitions—including `Create Journey`, `Execute Full Journey (Stream)`, `Approve Plan`, and `Send Journey Input`—map one-to-one onto the orchestration engine's public endpoints, covering the full lifecycle from journey creation through SSE-streamed execution to cancellation and state retrieval. The collection's lone external collaborator is the Execution Service itself, accessed as an HTTP API target rather than a compile-time dependency.

This zero-coupling profile is appropriate for a Bruno collection, which exists outside the application's module graph to enable manual testing, onboarding, and contract verification without introducing circular references or layering violations. The 12-item public surface mirrors the service's capability inventory: journey CRUD operations (`Create Journey`, `Update Journey`, `Cancel Journey`), streaming execution modes for full journeys, single phases, and single steps, human-in-the-loop approval (`Approve Plan`), event streaming (`Stream Journey Events`), and introspection endpoints (`Get Journey Payload`, `Get Journey State`, `Get Step Result`). Because Bruno collections are version-controlled HTTP request scripts rather than runtime modules, their "public surface" represents discoverable API operations rather than exported symbols.

For the 15 files that implement these requests—including `Create Journey.bru`, `Execute Full Journey (Stream).bru`, and `Approve Plan.bru`—see the Codebase Guide entry for `bruno-collection/Execution Service`, which enumerates each `.bru` file with its endpoint path, method, and payload structure.

_Domain hint: `Workflow/journey orchestration and execution testing`_

## Responsibility

Provides a Bruno API client collection for manually testing and documenting the Execution Service's HTTP endpoints. It covers the full journey lifecycle: creating, updating, and canceling journeys; executing full journeys, single phases, or single steps with Server-Sent Events (SSE) streaming; retrieving journey payloads, state, and step results; approving human-in-the-loop plans; sending resume/pause input signals; streaming live journey events; and checking service health. As an isolated collection with no code-level fan-in or fan-out, it serves as developer tooling and executable API documentation for the Execution Service.

## At a glance

| Dimension | Value |
|---|---|
| Files | 15 |
| Public surface | 13 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Create Journey`
- `Update Journey`
- `Cancel Journey`
- `Approve Plan`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Get Journey Payload`
- `Get Journey State`
- `Get Step Result`
- `Send Journey Input`
- `Stream Journey Events`
- `Health Check`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/Approve Plan.bru` | Bruno HTTP client configuration file that defines a POST request to approve a journey plan in the… | `journey_id`, `status` |
| `bruno-collection/Execution Service/Cancel Journey.bru` | Defines an API request to cancel a running journey execution. The cancellation allows currently r… | `Cancel Journey` |
| `bruno-collection/Execution Service/Create Journey.bru` | Defines an API endpoint configuration for creating a new journey execution with workflow phases a… | `Create Journey` |
| `bruno-collection/Execution Service/Execute Full Journey (Stream).bru` | This Bruno API collection file defines a streaming endpoint that executes a complete workflow jou… | `Execute Full Journey (Stream)` |
| `bruno-collection/Execution Service/Execute Single Phase (Stream).bru` | Defines an API endpoint that executes a single phase of a journey and streams real-time progress… | `Execute Single Phase (Stream)` |
| `bruno-collection/Execution Service/Execute Single Step (Stream).bru` | This file defines an API endpoint specification for executing selected steps from a workflow jour… | `Execute Single Step (Stream)` |
| `bruno-collection/Execution Service/Get Journey Payload.bru` | This file defines an API request to retrieve the complete workflow payload (phases, steps, and me… | `Get Journey Payload` |
| `bruno-collection/Execution Service/Get Journey State.bru` | Defines an API request to retrieve the current execution state of a journey, including progress m… | `Get Journey State` |
| `bruno-collection/Execution Service/Get Step Result.bru` | This file defines an API request to retrieve the execution result of a specific step within a jou… | `step_id`, `status`, `output`, … (+6) |
| `bruno-collection/Execution Service/Health Check.bru` | Defines an HTTP GET request to check the health status of the execution service. This file serves… | `Health Check` |
| `bruno-collection/Execution Service/Send Journey Input.bru` | This file defines an HTTP POST API request for sending input signals (resume/pause) to control a… | `res.status`, `res.body.status`, `res.body.signal`, … (+2) |
| `bruno-collection/Execution Service/Stream Journey Events.bru` | Defines an HTTP GET request configuration for streaming real-time execution events from a running… | `Stream Journey Events`, `GET /journeys/{journeyId}/executions/{executionId}/stream` |
| `bruno-collection/Execution Service/Update Journey.bru` | Defines a Bruno API collection request for updating an existing journey workflow. This PATCH endp… | `PATCH /journeys/{journey_id}`, `res.status`, `res.body.journey_id`, … (+1) |
| `bruno-collection/Execution Service/bruno.json` | Defines the Bruno collection metadata for the Execution Service API collection, specifying the co… | — |
| `bruno-collection/Execution Service/collection.bru` | Defines the collection-level metadata for the Execution Service Bruno API collection. This file s… | `Execution Service` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__execution__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
