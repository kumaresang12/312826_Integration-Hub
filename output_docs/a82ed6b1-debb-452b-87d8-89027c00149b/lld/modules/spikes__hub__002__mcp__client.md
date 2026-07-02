# Module — `spikes/HUB-002/mcp-client` (LLD)

The `spikes/HUB-002/mcp-client` module is a fully isolated spike prototype that implements a command-line client for orchestrating journey execution via the Model Context Protocol. With zero fan-in and zero fan-out, this module stands alone in the codebase—no other module depends on it, nor does it depend on any internal collaborators. Its public surface exports seven functions (`load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, `stream_journey_progress_from_tool`, `on_progress`, `execute_journey_from_file`, `main`) from `canvas.py`, which serves as both the orchestration logic and the Docker container entry point declared in the accompanying `Dockerfile`.

This architectural isolation reflects its status as a throwaway exploration: the module compiles journey manifests by calling remote MCP tools via `fastmcp`, streams real-time progress back to the console, and remains hermetically sealed from the rest of the system. The lack of collaborators means every capability—manifest loading, tool invocation, response extraction, progress streaming—is self-contained within the five files listed here. For a reader evaluating reusability or integration risk, note that this spike has no downstream consumers and exposes no side-effect surface to the broader workspace.

For a file-level breakdown of `canvas.py`, `Dockerfile`, `requirements.txt`, and supporting assets, consult the Codebase Guide entry for `spikes/HUB-002/mcp-client`.

_Domain hint: `MCP (Model Context Protocol) tooling / journey orchestration client (spike prototype)`_

## Responsibility

A standalone command-line MCP (Model Context Protocol) client spike that loads journey manifests from JSON files, compiles them via remote MCP tools using `fastmcp`, and streams real-time execution progress back to the user. Packaged as a Docker container based on Python 3.12, it runs `canvas.py` as its entry point and is isolated with no other modules in the workspace depending on it or depended upon by it.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 7 symbol(s) |
| Collaborators | 0 |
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
| `spikes/HUB-002/mcp-client/.gitignore` | This is a Git configuration file that specifies patterns for files and directories that should be… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application using Python 3.12 as the base, in… | — |
| `spikes/HUB-002/mcp-client/README.md` | This README file documents the Canvas client, providing installation instructions, usage examples… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file is a command-line MCP client that executes journey definitions by loading journey manif… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | Defines Python package dependencies for the MCP client project, listing required libraries and th… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
