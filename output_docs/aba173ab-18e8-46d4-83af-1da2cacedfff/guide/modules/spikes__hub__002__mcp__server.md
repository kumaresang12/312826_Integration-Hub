# Module — `spikes/HUB-002/mcp-server`

_Domain hint: `Journey orchestration / workflow execution via MCP (Model Context Protocol) tooling`_

## Responsibility

Implements a standalone MCP (Model Context Protocol) server spike for journey compilation, execution, and status monitoring. It exposes `journey_compile`, `journey_run`, and `journey_status` tool endpoints via FastMCP, backed by a thread-safe `SessionManager` that tracks journey definitions and run state in-memory, with Pydantic schemas validating journey structures and progress notifications. Packaged with a Dockerfile and requirements.txt for containerized deployment. The graph indicates this module is isolated — it is a self-contained spike (HUB-002) with no in-repo consumers or dependencies.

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
| `spikes/HUB-002/mcp-server/.gitignore` | This is a .gitignore file that specifies which files and directories should be excluded from vers… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Defines a Docker container image for the MCP (Model Context Protocol) server. It specifies the ba… | `Docker container image` |
| `spikes/HUB-002/mcp-server/README.md` | This README file documents the Journey MCP Server, providing comprehensive information about its… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty initialization file that marks the mcp-server directory as a Python package. It… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | This file specifies the Python package dependencies required for the mcp-server project. It lists… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | This file defines Pydantic schema models for journey management, including journey definitions wi… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | This file implements an MCP (Model Context Protocol) server that provides journey compilation, ex… | `journey_compile`, `journey_run`, `journey_status` |
| `spikes/HUB-002/mcp-server/session_manager.py` | This file implements a thread-safe SessionManager class that manages journey definitions, run sta… | `SessionManager` |

---

See also: [Modules index](index.md) — every module in this run.
