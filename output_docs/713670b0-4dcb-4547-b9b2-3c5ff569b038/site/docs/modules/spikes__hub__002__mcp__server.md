# Module — `spikes/HUB-002/mcp-server`

_Domain hint: `Journey orchestration / MCP tooling spike (HUB-002)`_

## Responsibility

Standalone spike implementation of a Model Context Protocol (MCP) server that compiles, executes, and monitors multi-step journeys. Exposes three MCP tools — `journey_compile`, `journey_run`, and `journey_status` — backed by a thread-safe `SessionManager` that tracks journey definitions and run state, with Pydantic schemas defining the request/response contract. Packaged with a Dockerfile and requirements for isolated deployment; per the graph, this module is isolated with no in-repo consumers or dependencies.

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

See also: [Modules index](index.md) — every module in this run.
