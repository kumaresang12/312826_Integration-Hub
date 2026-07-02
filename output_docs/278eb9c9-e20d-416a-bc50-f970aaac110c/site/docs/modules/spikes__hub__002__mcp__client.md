# Module — `spikes/HUB-002/mcp-client`

_Domain hint: `Journey execution / MCP tooling spike (HUB-002)`_

## Responsibility

Provides a standalone command-line MCP (Model Context Protocol) client for the HUB-002 spike that loads journey definitions from JSON manifests, compiles them via MCP server tools, and executes them while streaming real-time progress back to the user. Packaged as a Dockerized Python 3.12 application built around `canvas.py`, it operates in isolation (no intra-repo dependencies) and communicates externally with an MCP server through `FastMCPClient`.

## Public surface

- `canvas.py`
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `on_progress`
- `execute_journey_from_file`
- `main`
- `Dockerfile`
- `requirements.txt`

## Collaborators

- `fastmcp (external MCP server via FastMCPClient)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-client/.gitignore` | Defines Git ignore patterns for a Python MCP client project, excluding build artifacts, virtual e… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application. Uses Python 3.12-slim base image… | `Docker container image` |
| `spikes/HUB-002/mcp-client/README.md` | Documentation file that describes the Canvas real-time journey execution client, providing setup… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file is a command-line MCP (Model Context Protocol) client that loads journey definitions fr… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | Specifies Python package dependencies required for the MCP client spike project, enabling reprodu… | — |

---

See also: [Modules index](index.md) — every module in this run.
