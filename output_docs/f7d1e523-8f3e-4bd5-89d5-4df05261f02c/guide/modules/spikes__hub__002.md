# Module — `spikes/HUB-002`

_Domain hint: `Model Context Protocol (MCP) server prototyping / infrastructure spike`_

## Responsibility

Contains the HUB-002 spike: a proof-of-concept for a Minimal Journey MCP (Model Context Protocol) Server, packaged with Docker. Provides container build exclusion rules (`.dockerignore`), a `docker-compose.yml` orchestrating MCP server and client services with health checks, port mappings, and volume mounts, and a README documenting validation results, setup, configuration, testing, deployment, and API reference. This module is isolated in the dependency graph and serves as a standalone exploratory spike rather than a production dependency.

## Public surface

- `docker-compose.yml`
- `README.md`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `spikes/HUB-002/.dockerignore` | Specifies patterns for files and directories that Docker should exclude from the build context wh… | — |
| `spikes/HUB-002/README.md` | This README file documents the Minimal Journey MCP Server POC spike (HUB-002), providing validati… | — |
| `spikes/HUB-002/docker-compose.yml` | Defines a Docker Compose configuration to orchestrate MCP (Model Context Protocol) server and cli… | — |

---

See also: [Modules index](index.md) — every module in this run.
