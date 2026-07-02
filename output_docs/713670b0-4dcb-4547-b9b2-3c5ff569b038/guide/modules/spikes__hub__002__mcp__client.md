# Module — `spikes/HUB-002/mcp-client`

_Domain hint: `MCP (Model Context Protocol) client tooling for journey/workflow orchestration, likely in the Canvas API integration domain`_

## Responsibility

Provides a standalone command-line MCP (Model Context Protocol) client that loads journey definitions from JSON manifest files, compiles them via remote MCP tools, and executes them while streaming real-time progress updates. Packaged as a Docker container running Python 3.12-slim, it acts as a driver/orchestrator for journey execution workflows against an MCP server. Per the graph, this module is isolated (no fan-in or fan-out to other internal modules), functioning as an independent spike/prototype client.

## Public surface

- `load_journey_manifest`
- `call_mcp_tool`
- `extract_id_from_response`
- `stream_journey_progress_from_tool`
- `on_progress`
- `execute_journey_from_file`
- `main`

## Collaborators

- `fastmcp`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-client/.gitignore` | This is a .gitignore file that specifies which files and directories Git should ignore for the mc… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container configuration for the MCP client application. Sets up a Python 3.12-sl… | — |
| `spikes/HUB-002/mcp-client/README.md` | Provides documentation for the Canvas client project, including installation instructions, usage… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file provides a command-line MCP client that loads journey definitions from JSON files, comp… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that lists the external package dependencies needed for the MC… | — |

---

See also: [Modules index](index.md) — every module in this run.
