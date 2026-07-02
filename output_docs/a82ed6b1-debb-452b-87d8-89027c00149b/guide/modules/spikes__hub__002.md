# Module — `spikes/HUB-002`

_Domain hint: `MCP (Model Context Protocol) server spike / developer tooling proof-of-concept`_

## Responsibility

Contains the HUB-002 spike: a proof-of-concept 'Minimal Journey MCP Server' packaged for Docker-based orchestration. Provides build context configuration (`.dockerignore`), multi-container setup (`docker-compose.yml`) wiring together MCP server and client containers with networking, volumes, and environment variables, and documentation (`README.md`) covering validation results, features, setup, API endpoints, and architecture. This module is isolated in the dependency graph — it stands alone as an experimental spike rather than being consumed by or consuming other modules.

## Public surface

- `docker-compose.yml`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/.dockerignore` | Defines patterns for files and directories that should be excluded from the Docker build context,… | — |
| `spikes/HUB-002/README.md` | Documentation file for the Minimal Journey MCP Server proof-of-concept, detailing validation resu… | — |
| `spikes/HUB-002/docker-compose.yml` | Defines a Docker Compose configuration for orchestrating MCP (Model Context Protocol) server and… | — |

---

See also: [Modules index](index.md) — every module in this run.
