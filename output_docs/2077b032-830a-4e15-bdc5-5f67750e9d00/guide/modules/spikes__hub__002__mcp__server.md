# Module — `spikes/HUB-002/mcp-server`

_Domain hint: `Journey/workflow orchestration exposed via MCP tooling`_

## Responsibility

Implements a standalone MCP (Model Context Protocol) server that compiles, executes, and tracks journey scripts. The module exposes tools for validating journey definitions (`journey_compile`), running them with progress streaming (`journey_run`), and querying execution state (`journey_status`), with an in-memory `SessionManager` maintaining thread-safe lifecycle state for journeys and runs. Packaged as a Dockerized Python 3.12 service on port 8126, it is isolated with no intra-repo dependencies per the graph.

## Public surface

- `journey_compile`
- `journey_run`
- `journey_status`
- `SessionManager`
- `JourneyStep`
- `JourneyDefinition`
- `CompileResponse`
- `RunStatus`
- `RunResponse`
- `StatusResponse`
- `ProgressNotification`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-server/.gitignore` | Defines patterns for files and directories that should be ignored by Git version control, includi… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Defines a Docker container image for the MCP server application. Sets up Python 3.12 environment,… | — |
| `spikes/HUB-002/mcp-server/README.md` | This README provides documentation for the Journey MCP Server, describing its purpose as an MCP s… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty package initialization file that marks the mcp-server directory as a Python pack… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | Defines Python package dependencies for the MCP server project, specifying minimum versions for f… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | This file defines Pydantic schemas for a journey execution system, including models for journey d… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | Implements an MCP server for journey management, providing API endpoints to compile journey defin… | `journey_compile`, `journey_run`, `journey_status` |
| `spikes/HUB-002/mcp-server/session_manager.py` | Provides a thread-safe SessionManager class that stores and manages journey definitions, run inst… | `SessionManager` |

---

See also: [Modules index](index.md) — every module in this run.
