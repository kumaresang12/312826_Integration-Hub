# Module — `bruno-collection/jounery builder service`

_Domain hint: `AI agent orchestration / journey (workflow) builder API testing`_

## Responsibility

This module is a Bruno API test collection for the Journey Builder service, providing pre-configured HTTP request definitions that exercise the service's endpoints. It covers agent lifecycle management (register standard/marketplace agents, get, list, update status, delete), model discovery, health checks, chat completions in both streaming and non-streaming modes, and workflow execution via streaming. It functions as an API contract/testing artifact rather than runtime code, and per the graph is isolated from other modules in the repository.

## Public surface

- `Chat Completion (Non-Streaming)`
- `Chat Completion (Streaming)`
- `Delete Agent`
- `Execute Stream`
- `Get Agent`
- `Health Check`
- `List Agents`
- `List Models`
- `Register Agent (Marketplace)`
- `Register Agent (Standard)`
- `Update Agent Status`
- `Journey Builder API`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru` | This file defines a Bruno API collection request for sending a non-streaming chat completion requ… | `Chat Completion (Non-Streaming)` |
| `bruno-collection/jounery builder service/Chat Completion (Streaming).bru` | This Bruno HTTP request file defines a streaming chat completion API call to generate an AWS S3 f… | `Chat Completion (Streaming)` |
| `bruno-collection/jounery builder service/Delete Agent.bru` | This file defines a Bruno API test collection for deleting an agent via HTTP request. It sends a… | `Delete Agent` |
| `bruno-collection/jounery builder service/Execute Stream.bru` | This file defines a Bruno API collection request that executes a workflow in streaming mode, send… | `Execute Stream` |
| `bruno-collection/jounery builder service/Get Agent.bru` | This file defines an API request to retrieve agent details by agent_id. It is a Bruno collection… | `Get Agent` |
| `bruno-collection/jounery builder service/Health Check.bru` | This file defines a health check endpoint test for the journey builder service. It verifies that… | `Health Check` |
| `bruno-collection/jounery builder service/List Agents.bru` | Defines an API request configuration for listing agents in the journey builder service, with opti… | `List Agents` |
| `bruno-collection/jounery builder service/List Models.bru` | Defines an API request to retrieve a list of available models from the journey builder service. T… | `List Models` |
| `bruno-collection/jounery builder service/Register Agent (Marketplace).bru` | This file defines an API request to register an agent (Author Agent) in the marketplace via the J… | `Register Agent (Marketplace)`, `agent_id`, `status` |
| `bruno-collection/jounery builder service/Register Agent (Standard).bru` | This file defines an HTTP request to register a standard agent (analyze_customer_sentiment) in th… | `Register Agent (Standard) HTTP request`, `agent_id`, `status` |
| `bruno-collection/jounery builder service/Update Agent Status.bru` | This file defines an API request configuration for updating an agent's status in the journey buil… | `Update Agent Status` |
| `bruno-collection/jounery builder service/bruno.json` | Defines metadata configuration for a Bruno API collection named 'Journey Builder API', specifying… | `version`, `name`, `type`, … (+1) |
| `bruno-collection/jounery builder service/collection.bru` | Defines the collection metadata for the 'Journey Builder API' test suite in Bruno format. This fi… | `Journey Builder API` |

---

See also: [Modules index](index.md) — every module in this run.
