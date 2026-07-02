# Module — `bruno-collection/Execution Service`

_Domain hint: `Workflow/journey orchestration and execution testing`_

## Responsibility

Provides a Bruno API client collection for manually testing and documenting the Execution Service's HTTP endpoints. It covers the full journey lifecycle: creating, updating, and canceling journeys; executing full journeys, single phases, or single steps with Server-Sent Events (SSE) streaming; retrieving journey payloads, state, and step results; approving human-in-the-loop plans; sending resume/pause input signals; streaming live journey events; and checking service health. As an isolated collection with no code-level fan-in or fan-out, it serves as developer tooling and executable API documentation for the Execution Service.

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

## Collaborators

- `Execution Service (external HTTP API target)`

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

See also: [Modules index](index.md) — every module in this run.
