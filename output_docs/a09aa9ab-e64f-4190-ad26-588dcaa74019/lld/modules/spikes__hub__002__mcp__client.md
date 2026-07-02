# Module — `spikes/HUB-002/mcp-client` (LLD)

The `spikes/HUB-002/mcp-client` module is a standalone prototype with zero fan-in and zero fan-out, positioned entirely outside the internal dependency graph. Its responsibility is to serve as an MCP (Model Context Protocol) client that loads Canvas journey definitions from JSON manifests, invokes FastMCP tools to compile and run them, and streams real-time execution progress back to the caller. The six exported symbols—`load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, `stream_journey_progress_from_tool`, `execute_journey_from_file`, and `main`—form a public surface that no other module currently consumes, reinforcing its experimental status.

Because this is a spike living under `spikes/HUB-002`, the isolation is intentional: it validates the integration between Canvas workflows and the MCP tooling without requiring refactoring of production modules. The `canvas.py` file centralizes the orchestration logic, while the `Dockerfile` and `requirements.txt` ensure the spike can be packaged and executed independently. The absence of collaborators means the module carries no coupling risk, though any future promotion to production will require defining clear boundaries with the rest of the system.

For a file-level breakdown of the five artifacts in this module—including the `.gitignore`, `Dockerfile`, `README.md`, `canvas.py`, and `requirements.txt`—consult the Codebase Guide entry for `spikes/HUB-002/mcp-client`.

_Domain hint: `Canvas journey workflow orchestration via MCP (Model Context Protocol)`_

## Responsibility

Standalone spike module (HUB-002) providing an MCP (Model Context Protocol) client for executing and monitoring Canvas journey workflows. It loads journey definitions from JSON manifests, invokes FastMCP tools to compile and run them, and streams real-time execution progress. The module is packaged as a Docker container with pinned Python dependencies. Per the dependency graph, it is isolated with no fan-in or fan-out to other internal modules, indicating it is an experimental/prototype component.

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
| `spikes/HUB-002/mcp-client/.gitignore` | Configures Git to ignore Python bytecode files, package metadata directories, virtual environment… | — |
| `spikes/HUB-002/mcp-client/Dockerfile` | Defines a Docker container image for the MCP client application. Sets up a Python 3.12 environmen… | — |
| `spikes/HUB-002/mcp-client/README.md` | Documentation file for the Canvas real-time journey execution client. Provides installation instr… | — |
| `spikes/HUB-002/mcp-client/canvas.py` | This file implements an MCP (Model Context Protocol) client for executing and monitoring Canvas j… | `load_journey_manifest`, `call_mcp_tool`, `extract_id_from_response`, … (+3) |
| `spikes/HUB-002/mcp-client/requirements.txt` | This is a Python requirements file that lists project dependencies needed for installation via pi… | — |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/spikes__hub__002__mcp__client.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
