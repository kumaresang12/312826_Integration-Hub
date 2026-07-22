# Module — `spikes/HUB-002/mcp-server` (LLD)

The `spikes/HUB-002/mcp-server` module is a standalone Model Context Protocol service responsible for compiling, executing, and tracking journey scripts—multi-step workflows orchestrated via MCP tooling. With zero fan-in and zero fan-out, it sits in complete isolation from the rest of the codebase, functioning as a self-contained experimental spike packaged in Docker and exposed on port 8126. The public surface exports three primary tools (`journey_compile`, `journey_run`, `journey_status`) alongside domain types (`JourneyDefinition`, `JourneyStep`, `CompileResponse`, `RunStatus`, `ProgressNotification`) and a `SessionManager` that holds in-memory, thread-safe state for active journeys and runs.

Because the module has no collaborators and no dependency edges, it incurs no coupling risk but also receives no shared infrastructure from sibling modules—validation logic, logging conventions, and error handling are wholly local. The `Dockerfile` and `requirements.txt` establish the runtime boundary, while `schemas.py` anchors the Pydantic contracts governing compile/run/status payloads. This isolation makes the spike trivial to reason about in review but signals that any promotion to production would require establishing dependency edges for observability, configuration, and shared domain models.

For a file-by-file inventory of the eight artifacts (including `README.md`, `.gitignore`, and `__init__.py`), consult the **Codebase Guide** entry for `spikes/HUB-002/mcp-server`.

_Domain hint: `Journey/workflow orchestration exposed via MCP tooling`_

## Responsibility

Implements a standalone MCP (Model Context Protocol) server that compiles, executes, and tracks journey scripts. The module exposes tools for validating journey definitions (`journey_compile`), running them with progress streaming (`journey_run`), and querying execution state (`journey_status`), with an in-memory `SessionManager` maintaining thread-safe lifecycle state for journeys and runs. Packaged as a Dockerized Python 3.12 service on port 8126, it is isolated with no intra-repo dependencies per the graph.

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
| `spikes/HUB-002/mcp-server/.gitignore` | Defines patterns for files and directories that should be ignored by Git version control, includi… | — |
| `spikes/HUB-002/mcp-server/Dockerfile` | Defines a Docker container image for the MCP server application. Sets up Python 3.12 environment,… | — |
| `spikes/HUB-002/mcp-server/README.md` | This README provides documentation for the Journey MCP Server, describing its purpose as an MCP s… | — |
| `spikes/HUB-002/mcp-server/__init__.py` | This is an empty package initialization file that marks the mcp-server directory as a Python pack… | — |
| `spikes/HUB-002/mcp-server/requirements.txt` | Defines Python package dependencies for the MCP server project, specifying minimum versions for f… | — |
| `spikes/HUB-002/mcp-server/schemas.py` | This file defines Pydantic schemas for a journey execution system, including models for journey d… | `JourneyStep`, `JourneyDefinition`, `CompileResponse`, … (+4) |
| `spikes/HUB-002/mcp-server/server.py` | Implements an MCP server for journey management, providing API endpoints to compile journey defin… | `journey_compile`, `journey_run`, `journey_status` |
| `spikes/HUB-002/mcp-server/session_manager.py` | Provides a thread-safe SessionManager class that stores and manages journey definitions, run inst… | `SessionManager` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__server.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
