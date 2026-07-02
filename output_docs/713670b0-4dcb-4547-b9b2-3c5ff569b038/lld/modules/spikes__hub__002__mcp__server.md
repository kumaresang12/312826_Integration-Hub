# Module — `spikes/HUB-002/mcp-server` (LLD)

The `spikes/HUB-002/mcp-server` module is an isolated spike implementation of a Model Context Protocol server dedicated to journey orchestration—compiling multi-step definitions, executing runs, and reporting progress. With zero fan-in and zero fan-out, this module has no in-repo collaborators; it stands alone, packaged with a `Dockerfile` and `requirements.txt` for independent deployment, making it a leaf module in every sense.

The public surface exposes three MCP tools—`journey_compile`, `journey_run`, and `journey_status`—alongside core types (`SessionManager`, `JourneyDefinition`, `JourneyStep`, `CompileResponse`, `RunResponse`, `RunStatus`, `StatusResponse`, `ProgressNotification`) that define the request/response contract and internal state management. The thread-safe `SessionManager` maintains journey definitions and run state, while `schemas.py` houses the Pydantic schemas that enforce the wire protocol. Because the module is a spike, it carries no integration points with the rest of the codebase; any consumer would need to invoke the server over MCP rather than import its symbols directly.

For a complete file listing and purpose breakdown, consult the **Codebase Guide** entry for `spikes/HUB-002/mcp-server`.

_Domain hint: `Journey orchestration / MCP tooling spike (HUB-002)`_

## Responsibility

Standalone spike implementation of a Model Context Protocol (MCP) server that compiles, executes, and monitors multi-step journeys. Exposes three MCP tools — `journey_compile`, `journey_run`, and `journey_status` — backed by a thread-safe `SessionManager` that tracks journey definitions and run state, with Pydantic schemas defining the request/response contract. Packaged with a Dockerfile and requirements for isolated deployment; per the graph, this module is isolated with no in-repo consumers or dependencies.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 11 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `journey_compile`
- `journey_run`
- `journey_status`
- `SessionManager`
- `JourneyStep`
- `JourneyDefinition`
- `CompileResponse`
- `RunResponse`
- `RunStatus`
- `StatusResponse`
- `ProgressNotification`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-server/.gitignore` | This .gitignore file specifies patterns for files and directories that Git should exclude from ve… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Defines a Docker container image for the MCP server using Python 3.12 as the base image, with por… | — |
| `spikes/HUB-002/mcp-server/README.md` | This is a README documentation file for the Journey MCP Server. It explains the server's architec… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty package initializer file that marks the mcp-server directory as a Python package… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | This file specifies the Python package dependencies required for the MCP server project. It lists… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | This file defines Pydantic schemas for a journey compilation and execution system, including mode… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | This file implements an MCP (Model Context Protocol) server for compiling, executing, and monitor… | `journey_compile`, `journey_run`, `journey_status` |
| `spikes/HUB-002/mcp-server/session_manager.py` | Provides thread-safe management of journey definitions, run executions, and session tracking with… | `SessionManager` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__server.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
