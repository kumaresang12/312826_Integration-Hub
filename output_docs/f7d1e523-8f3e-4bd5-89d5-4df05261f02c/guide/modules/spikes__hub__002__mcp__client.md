# Module — `spikes/HUB-002/mcp-client`

_Domain hint: `MCP-based journey orchestration / workflow execution client`_

## Responsibility

Provides a standalone MCP (Model Context Protocol) client for loading, compiling, and executing journey manifests with real-time progress streaming. The module reads journey definitions from JSON files, invokes MCP server tools via `fastmcp`, and streams execution updates back to the caller. Packaged as a Dockerized Python 3.12 application, it operates as an isolated spike/prototype (HUB-002) with no in-repo module dependencies, intended to be run against an external MCP server.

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

See also: [Modules index](index.md) — every module in this run.
