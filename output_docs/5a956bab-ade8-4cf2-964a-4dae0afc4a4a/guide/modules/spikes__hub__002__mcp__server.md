# Module — `spikes/HUB-002/mcp-server`

_Domain hint: `AI assistant tooling / MCP server for Journey workflow compilation and execution`_

## Responsibility

Standalone spike (HUB-002) implementing a Journey MCP server that lets AI assistants compile, execute, and monitor Journey scripts via the MCP protocol. It exposes tools (`journey.compile`, `journey.run`, `journey.status`) built on FastMCP, backed by a thread-safe `SessionManager` for tracking definitions, runs, and sessions, with Pydantic `schemas` defining the wire contracts. Packaged as a Docker container running on port 8126. The graph marks this module as isolated — it has no in-repo dependents or dependencies and functions as a self-contained prototype.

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
| `spikes/HUB-002/mcp-server/.gitignore` | Specifies files and directories to be excluded from version control for Python projects, includin… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Dockerfile that builds a container image for the MCP server using Python 3.12 as the base, instal… | — |
| `spikes/HUB-002/mcp-server/README.md` | This file provides documentation for the Journey MCP Server, describing its purpose as an MCP ser… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty package initializer file that marks the mcp-server directory as a Python package… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | This requirements file specifies the Python package dependencies needed for the MCP server projec… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | This file defines Pydantic schemas for a journey/workflow system, including models for defining j… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | Implements an MCP server for journey compilation and execution, providing tools to compile journe… | `journey_compile`, `journey_run`, `journey_status` |
| `spikes/HUB-002/mcp-server/session_manager.py` | This file implements a thread-safe SessionManager class that manages journey definitions, runs, a… | `SessionManager` |

---

See also: [Modules index](index.md) — every module in this run.
