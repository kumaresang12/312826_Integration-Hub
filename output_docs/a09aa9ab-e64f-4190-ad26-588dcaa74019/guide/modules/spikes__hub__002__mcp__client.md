# Module — `spikes/HUB-002/mcp-client`

_Domain hint: `Canvas journey workflow orchestration via MCP (Model Context Protocol)`_

## Responsibility

Standalone spike module (HUB-002) providing an MCP (Model Context Protocol) client for executing and monitoring Canvas journey workflows. It loads journey definitions from JSON manifests, invokes FastMCP tools to compile and run them, and streams real-time execution progress. The module is packaged as a Docker container with pinned Python dependencies. Per the dependency graph, it is isolated with no fan-in or fan-out to other internal modules, indicating it is an experimental/prototype component.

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
| `spikes/HUB-002/mcp-client/.gitignore` | Configures Git to ignore Python bytecode files, package metadata directories, virtual environment… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application. Sets up a Python 3.12 environmen… | — |
| `spikes/HUB-002/mcp-client/README.md` | Documentation file for the Canvas real-time journey execution client. Provides installation instr… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file implements an MCP (Model Context Protocol) client for executing and monitoring Canvas j… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+3) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that lists project dependencies needed for installation via pi… | — |

---

See also: [Modules index](index.md) — every module in this run.
