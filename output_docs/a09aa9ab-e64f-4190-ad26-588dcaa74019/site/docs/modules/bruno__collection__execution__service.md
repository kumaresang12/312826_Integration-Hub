# Module — `bruno-collection/Execution Service`

_Domain hint: `Workflow/journey execution and orchestration API testing`_

## Responsibility

Provides a Bruno API testing collection for the Execution Service, defining HTTP request configurations to manage the full lifecycle of journey executions — creating, updating, approving plans, streaming execution events (full journey, single phase, single step) via Server-Sent Events, sending input signals, querying journey/step state and payloads, cancelling journeys, and health checking. This module is isolated (no fan-in/fan-out in the graph) and serves as a standalone API client/testing artifact for exercising the Execution Service's REST endpoints.

## Public surface

- `Create Journey`
- `Update Journey`
- `Approve Plan`
- `Cancel Journey`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Send Journey Input`
- `Stream Journey Events`
- `Get Journey Payload`
- `Get Journey State`
- `Get Step Result`
- `Health Check`
- `bruno.json`
- `collection.bru`

## Collaborators

- `Execution Service (external HTTP API)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/Approve Plan.bru` | This file defines a Bruno HTTP request configuration for approving a journey plan in the Executio… | `HTTP POST request to /v1/journeys/{journey_id}/plan/approve` |
| `bruno-collection/Execution Service/Cancel Journey.bru` | This file defines a Bruno API test that cancels a running journey execution by sending a DELETE r… | `Cancel Journey` |
| `bruno-collection/Execution Service/Create Journey.bru` | Defines an API request specification for creating a new journey execution with a multi-phase work… | `journey_id`, `status`, `created_at` |
| `bruno-collection/Execution Service/Execute Full Journey (Stream).bru` | This Bruno API collection file defines a request to execute a complete journey with streaming pro… | `Execute Full Journey (Stream)` |
| `bruno-collection/Execution Service/Execute Single Phase (Stream).bru` | Defines an API request configuration for executing a single phase of a journey with real-time str… | `Execute Single Phase (Stream).bru` |
| `bruno-collection/Execution Service/Execute Single Step (Stream).bru` | This Bruno API collection file defines an endpoint for executing one or more selected steps from… | `Execute Single Step (Stream)` |
| `bruno-collection/Execution Service/Get Journey Payload.bru` | This file defines an API request to retrieve the persisted workflow payload (phases and step defi… | `Get Journey Payload` |
| `bruno-collection/Execution Service/Get Journey State.bru` | This Bruno API collection file defines an HTTP request to retrieve the current state and progress… | `Get Journey State` |
| `bruno-collection/Execution Service/Get Step Result.bru` | Defines an HTTP GET request configuration to retrieve the execution result and event history of a… | `step_id`, `status`, `output`, … (+6) |
| `bruno-collection/Execution Service/Health Check.bru` | Defines a health check endpoint for the Execution Service that verifies the service is running an… | `Health Check GET request`, `200 status code assertion`, `res.body.service`, … (+1) |
| `bruno-collection/Execution Service/Send Journey Input.bru` | This file defines an HTTP POST request endpoint for sending input signals (resume, pause, comment… | `Send Journey Input` |
| `bruno-collection/Execution Service/Stream Journey Events.bru` | This file defines an HTTP GET endpoint configuration for establishing a Server-Sent Events (SSE)… | `Stream Journey Events` |
| `bruno-collection/Execution Service/Update Journey.bru` | This file defines an HTTP API endpoint configuration for updating an existing journey workflow. I… | `Update Journey` |
| `bruno-collection/Execution Service/bruno.json` | Defines metadata configuration for a Bruno API collection named 'Execution Service'. Specifies th… | — |
| `bruno-collection/Execution Service/collection.bru` | Defines metadata and configuration for a Bruno API collection named 'Execution Service'. This col… | `Execution Service` |

---

See also: [Modules index](index.md) — every module in this run.
