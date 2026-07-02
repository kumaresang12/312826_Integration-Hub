# Module — `bruno-collection/jounery builder service` (LLD)

The `bruno-collection/jounery builder service` directory houses a Bruno API collection artifact named "Journey Builder API" — a manually maintained test harness for the external journey builder service's HTTP surface. Its twelve exported definitions span agent lifecycle operations (`Register Agent (Standard)`, `Register Agent (Marketplace)`, `Get Agent`, `List Agents`, `Update Agent Status`, `Delete Agent`), model discovery (`List Models`), operational telemetry (`Health Check`), and two forms of chat completion (`Chat Completion (Non-Streaming)`, `Chat Completion (Streaming)`) alongside workflow execution streaming (`Execute Stream`). Files like `Chat Completion (Streaming).bru` and `Execute Stream.bru` configure streaming endpoints, while `Get Agent.bru` and `Delete Agent.bru` define standard CRUD interactions; the `.bru` extension signals Bruno's declarative HTTP request format.

This module exhibits zero fan-in and zero fan-out — it depends on no other modules in the codebase and no other modules depend on it. The collaborator list points to the live external journey builder service HTTP API, not a compile-time code dependency. Consequently this collection functions as a standalone developer/QA tooling artifact, useful for manual exploratory testing or onboarding scenarios but entirely outside the runtime dependency graph.

For the full file inventory (thirteen `.bru` request definitions) and domain context, consult the **Codebase Guide** entry for `bruno-collection/jounery builder service`.

_Domain hint: `API testing / QA tooling for an agent orchestration and workflow ('journey builder') service`_

## Responsibility

Provides a Bruno API collection ('Journey Builder API') containing HTTP request definitions for manually testing and interacting with the Journey Builder service. Covers agent lifecycle operations (register standard/marketplace agents, get, list, update status, delete), model discovery, health checks, and chat/workflow execution endpoints including both streaming and non-streaming chat completions and workflow step execution streaming. This module is isolated in the dependency graph (no fan-in or fan-out) and functions as a standalone developer/QA testing artifact rather than a runtime code dependency.

## At a glance

| Dimension | Value |
|---|---|
| Files | 13 |
| Public surface | 12 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Journey Builder API`
- `Chat Completion (Non-Streaming)`
- `Chat Completion (Streaming)`
- `Execute Stream`
- `Register Agent (Standard)`
- `Register Agent (Marketplace)`
- `Get Agent`
- `List Agents`
- `Update Agent Status`
- `Delete Agent`
- `List Models`
- `Health Check`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru` | This file defines a Bruno API test/request for sending a non-streaming chat completion request to… | `Chat Completion (Non-Streaming)` |
| `bruno-collection/jounery builder service/Chat Completion (Streaming).bru` | Defines a Bruno API collection request for streaming chat completion to generate a workflow for S… | `Chat Completion (Streaming)` |
| `bruno-collection/jounery builder service/Delete Agent.bru` | This file defines an API endpoint test for deleting an agent by agent_id. It validates that the d… | `Delete Agent` |
| `bruno-collection/jounery builder service/Execute Stream.bru` | This file defines an API request configuration for executing a workflow step with streaming respo… | `Execute Stream` |
| `bruno-collection/jounery builder service/Get Agent.bru` | This file defines an HTTP request configuration to retrieve agent details for a specified agent_i… | `Get Agent` |
| `bruno-collection/jounery builder service/Health Check.bru` | This file defines a health check API endpoint configuration for the journey builder service. It s… | `Health Check` |
| `bruno-collection/jounery builder service/List Agents.bru` | Defines an API request to list agents from the journey builder service, with optional filtering f… | `List Agents` |
| `bruno-collection/jounery builder service/List Models.bru` | This file defines a Bruno API collection request to retrieve a list of all available models from… | `List Models` |
| `bruno-collection/jounery builder service/Register Agent (Marketplace).bru` | Defines an API request specification for registering a marketplace-type agent in the journey buil… | `POST /api/v1/agents endpoint`, `marketplace agent registration request schema`, `agent_id b548f7d7-67d7-43db-9cc2-4e8aaaae72c4` |
| `bruno-collection/jounery builder service/Register Agent (Standard).bru` | Defines an API request configuration for registering a standard agent in the journey builder serv… | `Register Agent (Standard)` |
| `bruno-collection/jounery builder service/Update Agent Status.bru` | Defines a Bruno API collection request for updating an agent's status. It sends a PATCH request t… | `Update Agent Status` |
| `bruno-collection/jounery builder service/bruno.json` | Defines metadata for a Bruno API collection named 'Journey Builder API'. Specifies the collection… | — |
| `bruno-collection/jounery builder service/collection.bru` | This file defines the top-level collection metadata for a Bruno API collection named 'Journey Bui… | `Journey Builder API` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__jounery__builder__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
