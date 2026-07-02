# Module — `spikes/HUB-002/mcp-server` (LLD)

The `spikes/HUB-002/mcp-server` module implements a self-contained Model Context Protocol server for journey orchestration, exposing three tool endpoints—`journey_compile`, `journey_run`, and `journey_status`—that validate, execute, and monitor multi-step workflows. Its public surface centers on `SessionManager`, a thread-safe in-memory registry for journey definitions and run state, alongside Pydantic schemas (`JourneyDefinition`, `JourneyStep`, `CompileResponse`, `RunStatus`, `RunResponse`, `StatusResponse`, `ProgressNotification`) that enforce structural contracts for compilation results and progress tracking. The module's fan-in and fan-out are both zero, confirming it is an isolated spike with no in-repository collaborators or dependents; FastMCP wires the tool endpoints, but all orchestration logic remains internal.

Because this is a spike (HUB-002), the design prioritizes experimentation over integration: `SessionManager` holds state ephemerally in dictionaries rather than persisting to a database, and the Dockerfile packages the server as a standalone container with its own `requirements.txt`. This isolation makes the module easy to evaluate or discard without risking downstream breakage, though it also means any production adoption will require careful extraction and wiring into a shared persistence layer. The absence of collaborators simplifies reasoning about side effects—all I/O is scoped to MCP protocol messages—but readers should verify thread safety assumptions in `SessionManager` if concurrent tool calls are expected under load.

For a complete file manifest and lower-level code structure, consult the **Codebase Guide** entry for `spikes/HUB-002/mcp-server`, which enumerates `schemas.py`, `Dockerfile`, and the remaining implementation artifacts.

_Domain hint: `Journey orchestration / workflow execution via MCP (Model Context Protocol) tooling`_

## Responsibility

Implements a standalone MCP (Model Context Protocol) server spike for journey compilation, execution, and status monitoring. It exposes `journey_compile`, `journey_run`, and `journey_status` tool endpoints via FastMCP, backed by a thread-safe `SessionManager` that tracks journey definitions and run state in-memory, with Pydantic schemas validating journey structures and progress notifications. Packaged with a Dockerfile and requirements.txt for containerized deployment. The graph indicates this module is isolated — it is a self-contained spike (HUB-002) with no in-repo consumers or dependencies.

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
| `spikes/HUB-002/mcp-server/.gitignore` | This is a .gitignore file that specifies which files and directories should be excluded from vers… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Defines a Docker container image for the MCP (Model Context Protocol) server. It specifies the ba… | `Docker container image` |
| `spikes/HUB-002/mcp-server/README.md` | This README file documents the Journey MCP Server, providing comprehensive information about its… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty initialization file that marks the mcp-server directory as a Python package. It… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | This file specifies the Python package dependencies required for the mcp-server project. It lists… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | This file defines Pydantic schema models for journey management, including journey definitions wi… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | This file implements an MCP (Model Context Protocol) server that provides journey compilation, ex… | `journey_compile`, `journey_run`, `journey_status` |
| `spikes/HUB-002/mcp-server/session_manager.py` | This file implements a thread-safe SessionManager class that manages journey definitions, run sta… | `SessionManager` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__server.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
