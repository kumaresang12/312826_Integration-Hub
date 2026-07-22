# Module — `spikes/HUB-002/mcp-client` (LLD)

The `spikes/HUB-002/mcp-client` module is a self-contained prototype that loads journey manifests from JSON, compiles them, and drives execution via the Model Context Protocol, streaming progress updates back to the caller. Its public surface—`load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, `stream_journey_progress_from_tool`, `execute_journey_from_file`, and `main`—exposes the full orchestration pipeline, from file I/O through MCP tool invocation to real-time event streaming. With zero fan-in and zero fan-out, this module sits in complete isolation from the rest of the repository; it has no in-repo collaborators and no dependents, reflecting its status as a spike intended to validate MCP-based workflow execution against an external server.

The Docker packaging (Python 3.12, `fastmcp` dependency listed in `requirements.txt`) reinforces the boundary: `canvas.py` operates as a standalone entrypoint, pulling no other repo modules. This isolation accelerates iteration but also means the design decisions—manifest schema, tool invocation semantics, streaming protocol—remain unreviewed by the broader codebase. For a spike, that trade-off is acceptable; for promotion to production, the public surface will need careful refactoring to decouple I/O, protocol logic, and execution control.

Consult the **Codebase Guide** entry for `spikes/HUB-002/mcp-client` to see the five files—`.gitignore`, `Dockerfile`, `README.md`, `canvas.py`, `requirements.txt`—that compose this module.

_Domain hint: `MCP-based journey orchestration / workflow execution client`_

## Responsibility

Provides a standalone MCP (Model Context Protocol) client for loading, compiling, and executing journey manifests with real-time progress streaming. The module reads journey definitions from JSON files, invokes MCP server tools via `fastmcp`, and streams execution updates back to the caller. Packaged as a Dockerized Python 3.12 application, it operates as an isolated spike/prototype (HUB-002) with no in-repo module dependencies, intended to be run against an external MCP server.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `execute_journey_from_file`
- `main`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-client/.gitignore` | This .gitignore file specifies patterns for files and directories that Git should exclude from ve… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container configuration for an MCP client application. Sets up a Python 3.12 env… | — |
| `spikes/HUB-002/mcp-client/README.md` | This is a README documentation file for the Canvas client, explaining how to install, configure,… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file implements an MCP (Model Context Protocol) client that loads journey manifests from JSO… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+3) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that specifies package dependencies for the mcp-client project… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
