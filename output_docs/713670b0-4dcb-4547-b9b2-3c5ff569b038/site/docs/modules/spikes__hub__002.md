# Module — `spikes/HUB-002`

_Domain hint: `MCP (Model Context Protocol) server spike / exploratory prototype`_

## Responsibility

Contains the HUB-002 spike: a self-contained proof-of-concept for a Minimal Journey MCP Server, packaging its own Docker build/runtime configuration (`.dockerignore`, `docker-compose.yml`) and validation documentation (`README.md`). It is isolated from the rest of the codebase (no fan-in or fan-out in the module graph) and exists as an exploratory deliverable orchestrating an MCP server and client via Docker Compose.

## Public surface

- `docker-compose.yml services (MCP server and client)`
- `README.md documentation`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/.dockerignore` | This is a .dockerignore file that specifies which files and directories should be excluded from t… | — |
| `spikes/HUB-002/README.md` | Documentation file for the Minimal Journey MCP Server POC spike (HUB-002). Provides comprehensive… | — |
| `spikes/HUB-002/docker-compose.yml` | Docker Compose configuration file that orchestrates a multi-container application with MCP server… | — |

---

See also: [Modules index](index.md) — every module in this run.
