# Module — `spikes/HUB-002/mcp-client`

_Domain hint: `MCP (Model Context Protocol) tooling / journey orchestration client`_

## Responsibility

Standalone spike (HUB-002) implementing an MCP (Model Context Protocol) client called `canvas` that orchestrates journey execution against an MCP server. It loads journey manifests from JSON files, invokes MCP tools to compile and run journeys, and streams real-time progress updates back to the caller. The module is self-contained (isolated in the dependency graph) and packaged with a Dockerfile and requirements.txt for containerized execution.

## Public surface

- `canvas.py`
- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `on_progress`
- `execute_journey_from_file`
- `main`

## Collaborators

- `fastmcp (external MCP server/library)`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-client/.gitignore` | Specifies files and directories to be ignored by version control (Git) for a Python MCP client pr… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application. Uses Python 3.12 slim base image… | — |
| `spikes/HUB-002/mcp-client/README.md` | Documentation file for the Canvas client that provides installation instructions, usage examples,… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file is an MCP client that orchestrates journey execution by loading journey definitions fro… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that lists all external dependencies needed for the MCP client… | — |

---

See also: [Modules index](index.md) — every module in this run.
