# Module — `bruno-collection/jounery builder service`

_Domain hint: `API testing / workflow automation and agent orchestration (Journey Builder)`_

## Responsibility

Provides a Bruno API test collection for the Journey Builder service, defining HTTP request specifications covering agent lifecycle management (register standard/marketplace agents, get, list, update status, delete), model listing, health checks, chat completions (both streaming and non-streaming), and workflow execution streaming. This is a declarative test/documentation artifact for exercising the Journey Builder REST API; it is isolated in the module graph and has no code-level collaborators.

## Public surface

- `Journey Builder API`
- `Health Check`
- `List Models`
- `List Agents`
- `Get Agent`
- `Register Agent (Standard)`
- `Register Agent (Marketplace)`
- `Update Agent Status`
- `Delete Agent`
- `Chat Completion (Non-Streaming)`
- `Chat Completion (Streaming)`
- `Execute Stream`

## Collaborators

- `journey builder service (external HTTP API)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru` | Defines a Bruno API test/request configuration for a non-streaming chat completion endpoint that… | — |
| `bruno-collection/jounery builder service/Chat Completion (Streaming).bru` | This file defines an HTTP request configuration for a streaming chat completion API call. It send… | — |
| `bruno-collection/jounery builder service/Delete Agent.bru` | This Bruno API test file defines an HTTP DELETE request to remove an agent by agent_id. It valida… | `Delete Agent` |
| `bruno-collection/jounery builder service/Execute Stream.bru` | This file defines an HTTP API request to execute a workflow in streaming mode. It sends a POST re… | `POST /v1/execute/stream` |
| `bruno-collection/jounery builder service/Get Agent.bru` | Defines a Bruno API request to retrieve details of a specific agent by its agent_id from the jour… | `Get Agent` |
| `bruno-collection/jounery builder service/Health Check.bru` | Defines an API request to check the health status of the journey builder service by sending a GET… | `Health Check` |
| `bruno-collection/jounery builder service/List Agents.bru` | Defines an HTTP GET request to retrieve a list of agents from the journey builder service, with o… | `List Agents` |
| `bruno-collection/jounery builder service/List Models.bru` | This Bruno API collection file defines an HTTP GET request to retrieve all available models from… | `List Models` |
| `bruno-collection/jounery builder service/Register Agent (Marketplace).bru` | This file defines an HTTP request configuration for registering a marketplace agent (specifically… | `Register Agent (Marketplace)` |
| `bruno-collection/jounery builder service/Register Agent (Standard).bru` | This file defines an HTTP API endpoint configuration for registering a standard agent named 'anal… | `Register Agent (Standard)`, `analyze_customer_sentiment` |
| `bruno-collection/jounery builder service/Update Agent Status.bru` | This file defines an HTTP PATCH endpoint configuration for updating an agent's status, specifical… | `PATCH /api/agent/:agent_id/status` |
| `bruno-collection/jounery builder service/bruno.json` | This is a Bruno API collection configuration file that defines metadata for the Journey Builder A… | `Collection configuration`, `Journey Builder API` |
| `bruno-collection/jounery builder service/collection.bru` | Bruno API collection configuration file that defines metadata for the 'Journey Builder API' colle… | `Journey Builder API` |

---

See also: [Modules index](index.md) — every module in this run.
