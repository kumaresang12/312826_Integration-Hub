# Module — `spikes/HUB-002`

_Domain hint: `MCP (Model Context Protocol) server prototyping / developer journey tooling`_

## Responsibility

Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server. It provides the Docker-based scaffolding (compose file, dockerignore) and documentation needed to run and validate a minimal MCP server alongside a client, demonstrating core journey functionality in an isolated development environment. This module is isolated with no fan-in or fan-out to other modules in the codebase.

## Public surface

- `mcp-server`
- `mcp-client`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/.dockerignore` | Defines exclusion patterns for Docker build context to prevent unnecessary files from being copie… | — |
| `spikes/HUB-002/README.md` | This file provides comprehensive documentation for the Minimal Journey MCP Server POC spike (HUB-… | — |
| `spikes/HUB-002/docker-compose.yml` | Defines a Docker Compose configuration to orchestrate two services: an MCP server and an MCP clie… | `mcp-server`, `mcp-client` |

---

See also: [Modules index](index.md) — every module in this run.
