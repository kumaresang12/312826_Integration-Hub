# Module — `spikes/HUB-002`

_Domain hint: `Model Context Protocol (MCP) server proof-of-concept / developer infrastructure spike`_

## Responsibility

Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server. Provides Docker-based orchestration configuration (`docker-compose.yml`, `.dockerignore`) to run an MCP server alongside an MCP client with defined networking, volumes, and health checks, plus a `README.md` documenting validation, setup, API reference, and deployment for the POC. This module is isolated in the dependency graph (no fan-in or fan-out), consistent with its role as a standalone exploratory spike.

## Public surface

- `docker-compose.yml (mcp-server, mcp-client services)`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/.dockerignore` | This .dockerignore file specifies patterns for files and directories that should be excluded from… | — |
| `spikes/HUB-002/README.md` | This README file documents the Minimal Journey MCP Server POC (HUB-002 spike), providing validati… | — |
| `spikes/HUB-002/docker-compose.yml` | Defines a Docker Compose configuration that orchestrates MCP (Model Context Protocol) server and… | — |

---

See also: [Modules index](index.md) — every module in this run.
