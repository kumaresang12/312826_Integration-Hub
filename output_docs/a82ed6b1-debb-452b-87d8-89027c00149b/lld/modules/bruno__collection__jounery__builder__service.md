# Module — `bruno-collection/jounery builder service` (LLD)

The `bruno-collection/jounery builder service` directory holds a Bruno API testing collection targeting the external Journey Builder HTTP service, with zero fan-in and zero fan-out—it stands isolated from the rest of the codebase as a pure developer and QA tooling artifact. Its public surface comprises twelve named request definitions, from lifecycle operations (`Register Agent (Standard)`, `Update Agent Status`, `Delete Agent`) to AI-powered endpoints (`Chat Completion (Streaming)`, `Execute Stream`) and housekeeping calls (`Health Check`, `List Models`). Because this module neither imports nor exports code—collaborating only with the journey builder service's live API—it imposes no coupling risk and can evolve independently as the service contract changes.

Each `.bru` file in the collection captures a discrete HTTP request shape, including headers, query parameters, and example payloads. Files like `Chat Completion (Non-Streaming).bru` and `Execute Stream.bru` document streaming versus non-streaming interaction patterns, while `Register Agent (Marketplace).bru` and `Register Agent (Standard).bru` distinguish two agent registration workflows. The collection's isolation makes it a natural reference for integration testing and onboarding engineers who need to understand the service's REST surface without navigating the implementation.

For a full inventory of the thirteen `.bru` files in this directory, consult the **Codebase Guide** entry for `bruno-collection/jounery builder service`.

_Domain hint: `AI agent orchestration / workflow (journey) building and execution`_

## Responsibility

Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definitions for interacting with the service's REST endpoints. The collection covers agent lifecycle management (register, get, list, update status, delete), AI-powered workflow generation via streaming and non-streaming chat completions, workflow execution streaming, model listing, and health checks. This module is isolated in the dependency graph, serving as a standalone developer/QA tooling artifact for manually testing and documenting the Journey Builder service API.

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
- `Health Check`
- `List Models`
- `Register Agent (Standard)`
- `Register Agent (Marketplace)`
- `List Agents`
- `Get Agent`
- `Update Agent Status`
- `Delete Agent`
- `Chat Completion (Streaming)`
- `Chat Completion (Non-Streaming)`
- `Execute Stream`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru` | Defines an HTTP POST request configuration for a non-streaming chat completion API endpoint that… | `Chat Completion (Non-Streaming)` |
| `bruno-collection/jounery builder service/Chat Completion (Streaming).bru` | This file configures an HTTP POST request to a streaming chat completion endpoint that generates… | `Chat Completion (Streaming)` |
| `bruno-collection/jounery builder service/Delete Agent.bru` | Defines an HTTP DELETE request configuration for removing an agent via the journey builder servic… | `Delete Agent` |
| `bruno-collection/jounery builder service/Execute Stream.bru` | This file defines an HTTP POST request configuration for executing a workflow in streaming mode.… | `Execute Stream` |
| `bruno-collection/jounery builder service/Get Agent.bru` | This file defines an HTTP GET request configuration for retrieving agent details by agent_id from… | `Get Agent` |
| `bruno-collection/jounery builder service/Health Check.bru` | Defines a Bruno HTTP request configuration for health check endpoint verification. This file spec… | `Health Check` |
| `bruno-collection/jounery builder service/List Agents.bru` | This file defines an HTTP GET request configuration for retrieving a list of agents from the jour… | `List Agents` |
| `bruno-collection/jounery builder service/List Models.bru` | Defines an HTTP GET request configuration for retrieving a list of available models from the jour… | `List Models` |
| `bruno-collection/jounery builder service/Register Agent (Marketplace).bru` | This file defines an API request to register a marketplace-type agent (Author Agent) with the jou… | `Register Agent (Marketplace)`, `Author Agent` |
| `bruno-collection/jounery builder service/Register Agent (Standard).bru` | This file defines an API request to register a standard agent named 'O2C Analyze Customer Sentime… | — |
| `bruno-collection/jounery builder service/Update Agent Status.bru` | This file defines an HTTP API endpoint specification for updating the activation and enabled stat… | `Update Agent Status` |
| `bruno-collection/jounery builder service/bruno.json` | This file serves as the Bruno collection configuration for the Journey Builder API. It defines me… | `Journey Builder API collection metadata` |
| `bruno-collection/jounery builder service/collection.bru` | Defines the Bruno API collection metadata for the Journey Builder service, establishing the colle… | `Journey Builder API` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__jounery__builder__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
