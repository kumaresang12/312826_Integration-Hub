# Module — `spikes/HUB-002/mcp-client` (LLD)

The `spikes/HUB-002/mcp-client` module is a fully isolated spike that proves out command-line journey execution through the Model Context Protocol, exposing a ten-symbol public surface anchored by `canvas.py` and its entrypoint `main`. With zero fan-in and zero fan-out, this module demonstrates deliberate decoupling from the rest of the repository—its sole external collaborator is a `fastmcp` server reached via `FastMCPClient`, and it carries no dependencies on sibling modules. The public surface spans both application logic (`load_journey_manifest`, `call_mcp_tool`, `stream_journey_progress_from_tool`, `execute_journey_from_file`) and deployment artifacts (`Dockerfile`, `requirements.txt`), reflecting the spike's dual role as both proof-of-concept client code and a self-contained containerized runtime.

Because this module lives under `spikes/` and exhibits zero coupling to production paths, it functions as a leaf in the dependency graph—changes here propagate nowhere, making it safe ground for exploratory work on MCP integration patterns. The absence of dependent modules means no other code relies on its `on_progress` callback signature or `extract_id_from_response` helper; conversely, the empty dependency set confirms that journey manifest parsing and tool invocation logic remain local. Readers looking to understand how journey definitions flow from JSON through MCP compilation to streamed execution should trace the call chain from `main` through `execute_journey_from_file` and `stream_journey_progress_from_tool` within `canvas.py`.

For the complete file inventory and line-level purpose annotations, see the **Codebase Guide** entry for `spikes/HUB-002/mcp-client`.

_Domain hint: `Journey execution / MCP tooling spike (HUB-002)`_

## Responsibility

Provides a standalone command-line MCP (Model Context Protocol) client for the HUB-002 spike that loads journey definitions from JSON manifests, compiles them via MCP server tools, and executes them while streaming real-time progress back to the user. Packaged as a Dockerized Python 3.12 application built around `canvas.py`, it operates in isolation (no intra-repo dependencies) and communicates externally with an MCP server through `FastMCPClient`.

## At a glance

| Dimension | Value |
|---|---|
| Files | 5 |
| Public surface | 10 symbol(s) |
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
- `Dockerfile`
- `requirements.txt`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/mcp-client/.gitignore` | Defines Git ignore patterns for a Python MCP client project, excluding build artifacts, virtual e… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application. Uses Python 3.12-slim base image… | `Docker container image` |
| `spikes/HUB-002/mcp-client/README.md` | Documentation file that describes the Canvas real-time journey execution client, providing setup… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file is a command-line MCP (Model Context Protocol) client that loads journey definitions fr… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+4) |
| `spikes/HUB-002/mcp-client/requirements.txt` | Specifies Python package dependencies required for the MCP client spike project, enabling reprodu… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
