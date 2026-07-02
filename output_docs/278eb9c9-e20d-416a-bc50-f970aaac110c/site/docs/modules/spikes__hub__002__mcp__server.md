# Module — `spikes/HUB-002/mcp-server`

_Domain hint: `AI assistant tooling / MCP server for orchestrating multi-step 'journey' workflows (notes and todos management)`_

## Responsibility

Implements a standalone MCP (Model Context Protocol) server spike (HUB-002) that exposes a 'journey' lifecycle API — compiling multi-step journey definitions, executing them with progress tracking, and reporting run status. It packages a FastMCP-based server (`server.py`), Pydantic schemas for the journey/run/status contract (`schemas.py`), and a thread-safe in-memory session/run store (`session_manager.py`), along with Docker packaging (Dockerfile exposing port 8126) and Python dependency manifests. The module is isolated in the dependency graph, indicating it is a self-contained prototype not yet integrated with other modules in the repo.

## Public surface

- `journey_compile`
- `journey_run`
- `journey_status`
- `mcp`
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
| `spikes/HUB-002/mcp-server/.gitignore` | Specifies files and directories to be excluded from Git version control for a Python-based MCP se… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Dockerfile that defines the container image build process for the MCP server application. It spec… | `Docker container image` |
| `spikes/HUB-002/mcp-server/README.md` | Documentation file that describes the Journey MCP Server, including its purpose as an AI assistan… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty Python package initializer file that marks the mcp-server directory as a Python… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | This is a Python requirements file that specifies the package dependencies needed for the MCP ser… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | Defines Pydantic schemas for journey lifecycle operations in an MCP server, including journey def… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | This file implements an MCP (Model Context Protocol) server for managing and executing multi-step… | `journey_compile`, `journey_run`, `journey_status`, … (+1) |
| `spikes/HUB-002/mcp-server/session_manager.py` | This file provides thread-safe session management for journey definitions, runs, and sessions. It… | `SessionManager` |

---

See also: [Modules index](index.md) — every module in this run.
