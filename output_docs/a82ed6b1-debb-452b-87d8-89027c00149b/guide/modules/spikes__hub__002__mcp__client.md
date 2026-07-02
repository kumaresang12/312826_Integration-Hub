# Module — `spikes/HUB-002/mcp-client`

_Domain hint: `MCP (Model Context Protocol) tooling / journey orchestration client (spike prototype)`_

## Responsibility

A standalone command-line MCP (Model Context Protocol) client spike that loads journey manifests from JSON files, compiles them via remote MCP tools using `fastmcp`, and streams real-time execution progress back to the user. Packaged as a Docker container based on Python 3.12, it runs `canvas.py` as its entry point and is isolated with no other modules in the workspace depending on it or depended upon by it.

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

See also: [Modules index](index.md) — every module in this run.
