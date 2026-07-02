# Module — `bruno-collection/jounery builder service` (LLD)

The `bruno-collection/jounery builder service` directory holds a Bruno-format API testing collection for the Journey Builder service, packaging thirteen `.bru` request definitions that cover agent lifecycle operations (`Register Agent (Marketplace)`, `Register Agent (Standard)`, `Get Agent`, `List Agents`, `Update Agent Status`, `Delete Agent`), workflow execution (`Execute Stream`), chat completions (both streaming and non-streaming), model enumeration, and a health-check endpoint. This module exhibits zero fan-in and zero fan-out—no other module depends on it, and it declares no code-level collaborators—making it a leaf artifact strictly for developer-driven integration testing rather than runtime composition.

Because Bruno collections serialize request metadata as plain-text configuration files, the public surface enumerates request names instead of exported symbols: `Chat Completion (Streaming).bru`, `Delete Agent.bru`, `Execute Stream.bru`, and similar entries represent distinct HTTP scenarios that engineers run locally or in CI to validate the Journey Builder backend. The isolation of this collection means changes to the service's API contract must propagate manually into these `.bru` files; no static type-checking or module-level coupling will signal drift, placing the maintenance burden on test hygiene and versioning discipline.

For the complete file inventory and per-file purpose statements, consult the **Codebase Guide** entry for `bruno-collection/jounery builder service`, which lists all thirteen request definitions and the `collection.bru` manifest that ties them together.

_Domain hint: `AI agent orchestration / workflow (Journey Builder) API testing`_

## Responsibility

Provides a Bruno API testing collection for the Journey Builder service, containing HTTP request definitions for agent lifecycle management (register, get, list, update status, delete), workflow execution (streaming), chat completions (streaming and non-streaming), model listing, and health checks. Serves as a manual/scripted API testing harness for developers interacting with the Journey Builder service endpoints. This module is isolated with no code-level dependencies on other modules in the repository.

## At a glance

| Dimension | Value |
|---|---|
| Files | 13 |
| Public surface | 13 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Register Agent (Marketplace)`
- `Register Agent (Standard)`
- `Get Agent`
- `List Agents`
- `Update Agent Status`
- `Delete Agent`
- `Execute Stream`
- `Chat Completion (Streaming)`
- `Chat Completion (Non-Streaming)`
- `List Models`
- `Health Check`
- `collection.bru`
- `bruno.json`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `bruno-collection/jounery builder service/Chat Completion (Non-Streaming).bru` | Defines an HTTP POST request configuration for obtaining a non-streaming chat completion response… | `Chat Completion (Non-Streaming).bru` |
| `bruno-collection/jounery builder service/Chat Completion (Streaming).bru` | Defines an HTTP POST request configuration for streaming chat completions from an AI service, spe… | `Chat Completion (Streaming).bru` |
| `bruno-collection/jounery builder service/Delete Agent.bru` | Defines an HTTP DELETE request endpoint for removing an agent by agent_id. Includes validation te… | `Delete Agent` |
| `bruno-collection/jounery builder service/Execute Stream.bru` | Defines an HTTP POST request configuration for executing a workflow in streaming mode via the /v1… | `Execute Stream` |
| `bruno-collection/jounery builder service/Get Agent.bru` | This file defines a Bruno HTTP request configuration for retrieving an agent by its agent_id via… | `Get Agent` |
| `bruno-collection/jounery builder service/Health Check.bru` | Defines a Bruno API collection request for performing a health check on the journey builder servi… | `Health Check` |
| `bruno-collection/jounery builder service/List Agents.bru` | Defines an HTTP GET request configuration for retrieving a list of agents from the journey builde… | `List Agents` |
| `bruno-collection/jounery builder service/List Models.bru` | Defines an HTTP GET request to retrieve a list of available models from the journey builder servi… | `List Models.bru` |
| `bruno-collection/jounery builder service/Register Agent (Marketplace).bru` | This Bruno API collection file defines an HTTP request to register an agent with the Journey Buil… | `Register Agent (Marketplace)` |
| `bruno-collection/jounery builder service/Register Agent (Standard).bru` | This file defines an API request specification for registering a standard agent with the Journey… | `Register Agent (Standard)` |
| `bruno-collection/jounery builder service/Update Agent Status.bru` | This file defines an API request specification for updating the status of an agent in the Journey… | `Update Agent Status` |
| `bruno-collection/jounery builder service/bruno.json` | Defines metadata for the Bruno API collection named 'Journey Builder API', specifying version, co… | `version`, `name`, `type`, … (+1) |
| `bruno-collection/jounery builder service/collection.bru` | Defines a Bruno API collection configuration file for the 'Journey Builder API'. This file serves… | `Journey Builder API` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/bruno__collection__jounery__builder__service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
