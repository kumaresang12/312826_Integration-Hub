# Module — `bruno-collection/Execution Service`

_Domain hint: `Workflow orchestration / journey execution API testing`_

## Responsibility

This module is a Bruno API test/documentation collection for the Execution Service, providing HTTP request specifications for managing journey workflow executions. It covers the full lifecycle of journey operations including creation, updating, cancellation, retrieval of state and payloads, step-level result inspection, human-in-the-loop approvals and input signals, and multiple streaming execution modes (full journey, single phase, single step) via Server-Sent Events. The collection is isolated with no dependencies on or from other modules in the graph, serving as a standalone API client/testing artifact for the external Execution Service.

## Public surface

- `Create Journey`
- `Update Journey`
- `Cancel Journey`
- `Approve Plan`
- `Get Journey State`
- `Get Journey Payload`
- `Get Step Result`
- `Send Journey Input`
- `Stream Journey Events`
- `Execute Full Journey (Stream)`
- `Execute Single Phase (Stream)`
- `Execute Single Step (Stream)`
- `Health Check`

## Collaborators

- `Execution Service (external HTTP API)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/Execution Service/Approve Plan.bru` | This is a Bruno HTTP test file that defines a POST request to approve a journey plan via the Exec… | — |
| `bruno-collection/Execution Service/Cancel Journey.bru` | Defines an API request specification for gracefully canceling a running journey execution. It sen… | `Cancel Journey` |
| `bruno-collection/Execution Service/Create Journey.bru` | This file defines an API request for creating a new journey execution in the Execution Service. I… | `journey_id`, `status`, `created_at` |
| `bruno-collection/Execution Service/Execute Full Journey (Stream).bru` | Defines an API request to execute a complete journey workflow with real-time streaming of executi… | `Execute Full Journey (Stream)` |
| `bruno-collection/Execution Service/Execute Single Phase (Stream).bru` | This file defines an API request to execute all steps within a single phase of a journey and stre… | `Execute Single Phase (Stream)` |
| `bruno-collection/Execution Service/Execute Single Step (Stream).bru` | This file defines an API endpoint for executing one or more selected steps from a journey by thei… | `Execute Single Step (Stream)` |
| `bruno-collection/Execution Service/Get Journey Payload.bru` | This file defines an API endpoint request for retrieving the complete workflow payload of a journ… | `Get Journey Payload` |
| `bruno-collection/Execution Service/Get Journey State.bru` | Defines an API request configuration for retrieving the execution state of a journey, including p… | `Get Journey State` |
| `bruno-collection/Execution Service/Get Step Result.bru` | This file defines an API request to retrieve the execution result and event history for a specifi… | `step_id`, `status`, `output`, … (+6) |
| `bruno-collection/Execution Service/Health Check.bru` | Defines a health check API request for the Execution Service that verifies the service is operati… | `Health Check` |
| `bruno-collection/Execution Service/Send Journey Input.bru` | This Bruno API collection file defines an HTTP request for sending input to a running journey ste… | `Send Journey Input` |
| `bruno-collection/Execution Service/Stream Journey Events.bru` | This file defines an API endpoint configuration for streaming real-time journey execution events… | `Stream Journey Events endpoint`, `SSE stream of execution events`, `execution_metadata`, … (+5) |
| `bruno-collection/Execution Service/Update Journey.bru` | This file defines an HTTP API request specification for updating an existing journey workflow def… | `Update Journey` |
| `bruno-collection/Execution Service/bruno.json` | Defines the Bruno collection metadata for the Execution Service API, specifying collection name,… | `Execution Service`, `version`, `type`, … (+1) |
| `bruno-collection/Execution Service/collection.bru` | Defines the top-level Bruno collection configuration for the Execution Service API collection. Th… | `Execution Service` |

---

See also: [Modules index](index.md) — every module in this run.
