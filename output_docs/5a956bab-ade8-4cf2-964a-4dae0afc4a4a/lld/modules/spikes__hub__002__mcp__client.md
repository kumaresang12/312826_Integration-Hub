# Module — `spikes/HUB-002/mcp-client` (LLD)

The `spikes/HUB-002/mcp-client` module implements a standalone journey orchestration client that speaks the Model Context Protocol (MCP), packaged with `Dockerfile` and `requirements.txt` for containerized execution. `canvas.py` exposes eight public symbols—`load_journey_manifest`, `call_mcp_tool`, `stream_journey_progress_from_tool`, `execute_journey_from_file`, and `main` among them—forming a complete surface for loading journey definitions from JSON, invoking remote MCP tools to compile and run those journeys, and streaming real-time progress updates back to the caller via an `on_progress` callback. The single external collaborator is the fastmcp library, which provides the MCP server and client primitives.

This module exhibits zero fan-in and zero fan-out, confirming its isolation within the dependency graph as a true spike. No other module in the codebase imports from it, and it imports from no peer modules—only the external fastmcp package. The self-contained nature makes it suitable for rapid prototyping or experimental integration of MCP-based workflows without coupling to the broader system architecture.

The complete file inventory and detailed symbol breakdown appear in the Codebase Guide entry for `spikes/HUB-002/mcp-client`, which enumerates all five files (`.gitignore`, `Dockerfile`, `README.md`, `canvas.py`, `requirements.txt`) and their internal responsibilities.

_Domain hint: `MCP (Model Context Protocol) tooling / journey orchestration client`_

## Responsibility

Standalone spike (HUB-002) implementing an MCP (Model Context Protocol) client called `canvas` that orchestrates journey execution against an MCP server. It loads journey manifests from JSON files, invokes MCP tools to compile and run journeys, and streams real-time progress updates back to the caller. The module is self-contained (isolated in the dependency graph) and packaged with a Dockerfile and requirements.txt for containerized execution.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 8 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `canvas.py`
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `on_progress`
- `execute_journey_from_file`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-client/.gitignore` | Specifies files and directories to be ignored by version control (Git) for a Python MCP client pr… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application. Uses Python 3.12 slim base image… | — |
| `spikes/HUB-002/mcp-client/README.md` | Documentation file for the Canvas client that provides installation instructions, usage examples,… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file is an MCP client that orchestrates journey execution by loading journey definitions fro… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that lists all external dependencies needed for the MCP client… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
