# Module — `spikes/HUB-002/mcp-server`

_Domain hint: `Journey orchestration / workflow execution exposed via the Model Context Protocol (MCP)`_

## Responsibility

Standalone spike implementation of a Journey MCP (Model Context Protocol) server that exposes tools for compiling, running, and querying multi-step journey definitions. The module packages a FastMCP-based service (`server.py`) with Pydantic schemas (`schemas.py`) for journey/run/status payloads and a thread-safe in-memory `SessionManager` for tracking journey definitions and their runs. It is containerized via a Dockerfile and declares its Python dependencies in requirements.txt. The graph indicates this module is isolated (no intra-repo fan-in or fan-out), consistent with its role as an exploratory HUB-002 spike.

## Public surface

- `journey_compile`
- `journey_run`
- `journey_status`
- `mcp`
- `JourneyStep`
- `JourneyDefinition`
- `CompileResponse`
- `RunStatus`
- `RunResponse`
- `StatusResponse`
- `ProgressNotification`
- `SessionManager`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-server/.gitignore` | Specifies files and directories to exclude from version control for the MCP server project, preve… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Defines a Docker container image for the MCP server application. Sets up a Python runtime environ… | — |
| `spikes/HUB-002/mcp-server/README.md` | This README file documents the Journey MCP Server, providing installation instructions, usage gui… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty initialization file that marks the mcp-server directory as a Python package. It… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | Specifies Python package dependencies for the MCP server project, including fastmcp for MCP funct… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | Defines Pydantic schemas for a journey orchestration system, including journey definitions with v… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | This file implements an MCP (Model Context Protocol) server for managing and executing multi-step… | `journey_compile`, `journey_run`, `journey_status`, … (+1) |
| `spikes/HUB-002/mcp-server/session_manager.py` | This file provides a thread-safe in-memory storage manager for journey definitions, run execution… | `SessionManager` |

---

See also: [Modules index](index.md) — every module in this run.
