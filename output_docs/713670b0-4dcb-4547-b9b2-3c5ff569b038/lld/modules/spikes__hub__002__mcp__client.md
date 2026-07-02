# Module — `spikes/HUB-002/mcp-client` (LLD)

The `spikes/HUB-002/mcp-client` module serves as a standalone command-line orchestrator that loads journey definitions from JSON manifests, compiles them via remote MCP tools, and streams real-time progress updates back to the user. Its public surface—seven exported symbols including `load_journey_manifest`, `call_mcp_tool`, `stream_journey_progress_from_tool`, and `execute_journey_from_file`—centers on remote invocation and event streaming rather than domain logic. The module exhibits zero fan-in and zero fan-out, meaning no other internal module depends on it and it depends on none; its sole external collaborator is `fastmcp`, positioning it as an isolated spike or prototype client within the broader system.

Packaged as a Docker container running Python 3.12-slim (see `Dockerfile`), the module functions as a composition root for journey execution workflows against an MCP server. The isolation signals its experimental nature: changes here cannot ripple into production modules, and it cannot be reused by other components without explicit extraction. This independence is typical of spike work—rapid iteration without coupling—but also means the module's orchestration patterns (progress streaming, tool invocation) may need re-implementation if promoted to a shared library. The entry point `main` in `canvas.py` ties together manifest loading, remote compilation, and execution in a linear CLI flow.

For the five files that implement this client—including `canvas.py`, `requirements.txt`, and the README—consult the Codebase Guide entry for `spikes/HUB-002/mcp-client`, which enumerates each file's purpose and surface.

_Domain hint: `MCP (Model Context Protocol) client tooling for journey/workflow orchestration, likely in the Canvas API integration domain`_

## Responsibility

Provides a standalone command-line MCP (Model Context Protocol) client that loads journey definitions from JSON manifest files, compiles them via remote MCP tools, and executes them while streaming real-time progress updates. Packaged as a Docker container running Python 3.12-slim, it acts as a driver/orchestrator for journey execution workflows against an MCP server. Per the graph, this module is isolated (no fan-in or fan-out to other internal modules), functioning as an independent spike/prototype client.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 7 symbol(s) |
| Collaborators | 1 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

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
| `spikes/HUB-002/mcp-client/.gitignore` | This is a .gitignore file that specifies which files and directories Git should ignore for the mc… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container configuration for the MCP client application. Sets up a Python 3.12-sl… | — |
| `spikes/HUB-002/mcp-client/README.md` | Provides documentation for the Canvas client project, including installation instructions, usage… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file provides a command-line MCP client that loads journey definitions from JSON files, comp… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that lists the external package dependencies needed for the MC… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
