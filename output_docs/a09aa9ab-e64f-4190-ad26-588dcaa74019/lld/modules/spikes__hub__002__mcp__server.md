# Module — `spikes/HUB-002/mcp-server` (LLD)

The `spikes/HUB-002/mcp-server` directory delivers a standalone spike for exposing journey orchestration primitives—compile, run, status—over the Model Context Protocol. With zero fan-in and zero fan-out, the module is intentionally isolated from the rest of the codebase; its twelve-symbol public surface (`journey_compile`, `journey_run`, `journey_status`, `JourneyDefinition`, `RunStatus`, `SessionManager`, and six Pydantic schema classes) exists solely to prove the HUB-002 hypothesis that MCP can viably wrap multi-step workflows. The server is implemented in `server.py` atop FastMCP, paired with `schemas.py` for type-safe request/response payloads and an in-memory thread-safe `SessionManager` for tracking journey definitions and their execution runs.

Because this is a spike, the module carries its own `Dockerfile` and `requirements.txt` rather than integrating into shared infrastructure; the containerization and dependency pinning reinforce its role as a self-contained experiment. The absence of any collaborators means the design is unconstrained by existing contracts, but also that insights won't propagate automatically—lessons learned here must be manually extracted and migrated if the spike graduates. A `README.md` documents the server's usage patterns for engineers evaluating the MCP approach.

Consult the **Codebase Guide** entry for `spikes/HUB-002/mcp-server` to see the full file manifest and the purpose of each artifact in this exploratory module.

_Domain hint: `Journey orchestration / workflow execution exposed via the Model Context Protocol (MCP)`_

## Responsibility

Standalone spike implementation of a Journey MCP (Model Context Protocol) server that exposes tools for compiling, running, and querying multi-step journey definitions. The module packages a FastMCP-based service (`server.py`) with Pydantic schemas (`schemas.py`) for journey/run/status payloads and a thread-safe in-memory `SessionManager` for tracking journey definitions and their runs. It is containerized via a Dockerfile and declares its Python dependencies in requirements.txt. The graph indicates this module is isolated (no intra-repo fan-in or fan-out), consistent with its role as an exploratory HUB-002 spike.

## At a glance

| Dimension | Value |
|---|---|
| Files | 8 |
| Public surface | 12 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__server.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
