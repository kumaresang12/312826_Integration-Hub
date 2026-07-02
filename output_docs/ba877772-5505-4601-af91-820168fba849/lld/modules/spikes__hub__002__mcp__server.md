# Module — `spikes/HUB-002/mcp-server` (LLD)

The `spikes/HUB-002/mcp-server` module is a fully isolated prototype with zero fan-in and zero fan-out, implementing a Model Context Protocol server that exposes Journey workflow compilation and execution as AI-assistant-callable tools. It surfaces three MCP tools—`journey_compile`, `journey_run`, and `journey_status`—alongside eleven public classes and type definitions (`SessionManager`, `JourneyStep`, `JourneyDefinition`, `CompileResponse`, `RunStatus`, `RunResponse`, `StatusResponse`, `ProgressNotification`) that form the server's wire contract, all built on the FastMCP framework and Pydantic schemas for strict type validation. The module's responsibility statement explicitly flags it as a self-contained spike with no in-repo collaborators, meaning changes here cannot break downstream modules and updates to the rest of the codebase will not cascade into this experimental surface.

Because this module sits outside the dependency graph, engineers evaluating it should treat it as a design sketch rather than production infrastructure—there is no composition root wiring it into the main application, and the `SessionManager`'s thread-safe state tracking exists only within the Docker container's lifecycle (port 8126). The public surface is intentionally broad for a prototype, exporting both high-level tool entry points and granular schema types, which would typically signal a layering violation but here reflects the spike's goal of rapid exploration without encapsulation discipline.

For the complete file inventory—including `Dockerfile`, `requirements.txt`, `schemas.py`, and the `.gitignore`—consult the **Codebase Guide** entry for `spikes/HUB-002/mcp-server`, which enumerates all eight files and their individual purposes.

_Domain hint: `AI assistant tooling / MCP server for Journey workflow compilation and execution`_

## Responsibility

Standalone spike (HUB-002) implementing a Journey MCP server that lets AI assistants compile, execute, and monitor Journey scripts via the MCP protocol. It exposes tools (`journey.compile`, `journey.run`, `journey.status`) built on FastMCP, backed by a thread-safe `SessionManager` for tracking definitions, runs, and sessions, with Pydantic `schemas` defining the wire contracts. Packaged as a Docker container running on port 8126. The graph marks this module as isolated — it has no in-repo dependents or dependencies and functions as a self-contained prototype.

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

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__server.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
