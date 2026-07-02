# Module — `bruno-collection/jounery builder service` (LLD)

The `bruno-collection/jounery builder service` directory holds an isolated Bruno API collection that exercises the REST endpoints of the Journey Builder service (localhost:8001) and its chat completion dependency (localhost:8000). With zero fan-in and zero fan-out, this module exists purely as a developer tooling artifact — manual invocation and validation rather than runtime integration. The collection's twelve public endpoints span agent lifecycle (registration via standard and marketplace paths, status updates, deletion), model discovery, streaming workflow execution, and both streaming and non-streaming chat completions for AI-driven workflow generation.

Bruno request files like `Chat Completion (Streaming).bru`, `Execute Stream.bru`, and `Register Agent (Marketplace).bru` document the exact HTTP shape developers need when calling the journey builder's orchestration layer. The collaborator list makes explicit that this testing surface targets two distinct local services: the core journey builder at 8001 and the chat completions endpoint at 8000. Because the collection is self-contained with no code dependencies, onboarding engineers can use it immediately to probe the system without navigating layered module boundaries or worrying about side-effect leakage.

For the full file inventory (all 13 `.bru` request definitions, including `Health Check.bru`, `Get Agent.bru`, and `Delete Agent.bru`), consult the Codebase Guide entry for `bruno-collection/jounery builder service`.

_Domain hint: `API testing / developer tooling for an agent orchestration and journey/workflow builder platform (A2A protocol)`_

## Responsibility

Provides a Bruno API collection ('Journey Builder API') that documents and exercises the HTTP endpoints of the Journey Builder service running on localhost:8001 (with chat completion endpoints on localhost:8000). The collection covers agent lifecycle operations (register standard/marketplace agents, get, list, update status, delete), model listing, workflow execution via streaming, chat completions (streaming and non-streaming) for generating workflows, and service health checks. This module is an isolated tooling/testing artifact — it has no code fan-in or fan-out — meant to help developers manually invoke and validate the Journey Builder service's REST API.

## At a glance

| Dimension | Value |
|---|---|
| Files | 13 |
| Public surface | 12 symbol(s) |
| Collaborators | 2 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Health Check`
- `List Agents`
- `Get Agent`
- `Register Agent (Standard)`
- `Register Agent (Marketplace)`
- `Update Agent Status`
- `Delete Agent`
- `List Models`
- `Execute Stream`
- `Chat Completion (Streaming)`
- `Chat Completion (Non-Streaming)`
- `Journey Builder API collection`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru` | Defines an API request configuration for sending a non-streaming chat completion request to gener… | `Chat Completion (Non-Streaming)` |
| `bruno-collection/jounery builder service/Chat Completion (Streaming).bru` | Defines an API request configuration for streaming chat completion to generate S3 file upload wor… | `Chat Completion (Streaming)` |
| `bruno-collection/jounery builder service/Delete Agent.bru` | This file defines an API request specification for deleting an agent by agent_id. It validates th… | `Delete Agent` |
| `bruno-collection/jounery builder service/Execute Stream.bru` | This file defines a Bruno API test/request for executing a workflow in streaming mode. It sends a… | — |
| `bruno-collection/jounery builder service/Get Agent.bru` | This file is a Bruno HTTP request definition for retrieving agent details from the journey builde… | `GET /v1/agents/{{agent_id}}` |
| `bruno-collection/jounery builder service/Health Check.bru` | This file defines a Bruno API collection request for checking the health status of the journey bu… | `Health Check` |
| `bruno-collection/jounery builder service/List Agents.bru` | This Bruno API collection file defines an HTTP request to retrieve a list of agents from the jour… | `List Agents` |
| `bruno-collection/jounery builder service/List Models.bru` | This Bruno API collection file defines a request to list all available models from the journey bu… | `List Models` |
| `bruno-collection/jounery builder service/Register Agent (Marketplace).bru` | Defines a Bruno HTTP test specification for registering a marketplace-type agent in the journey b… | — |
| `bruno-collection/jounery builder service/Register Agent (Standard).bru` | This file defines an HTTP API request configuration for registering a standard agent with the A2A… | `Register Agent (Standard)`, `HTTP POST /agents/register`, `agent_id`, … (+1) |
| `bruno-collection/jounery builder service/Update Agent Status.bru` | This file defines an HTTP API request configuration for updating an agent's activation and enable… | `Update Agent Status` |
| `bruno-collection/jounery builder service/bruno.json` | Defines metadata and configuration for the Bruno API collection named 'jounery builder service',… | `Collection configuration` |
| `bruno-collection/jounery builder service/collection.bru` | This file defines metadata for a Bruno API collection named 'Journey Builder API'. It serves as t… | `Journey Builder API` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__jounery__builder__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
