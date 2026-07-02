# Module — `src/reinvention_ai_integration_hub/services/litellm_service` (LLD)

The `src/reinvention_ai_integration_hub/services/litellm_service` module functions as an operationally deployed artifact rather than a library consumed by other Python modules. It packages a complete LiteLLM proxy deployment—including PostgreSQL persistence, health checks via `healthcheck.py`, and a dedicated sync container built from `Dockerfile.sync`—orchestrated through `docker-compose.yml`. The public surface exports `Config` for environment-driven parameterization, `sync_mcp_servers_to_db` to push MCP server definitions from YAML into the proxy's database via HTTP, and the Docker composition itself, which grants multi-tenant access to OpenAI, Anthropic, Vertex AI, and Azure OpenAI. Its fan-in and fan-out are both zero: no in-repo module imports it, and it imports no sibling modules, confirming its role as a standalone service boundary.

This isolation is by design—integration happens at runtime through the LiteLLM HTTP API and shared PostgreSQL state, not through Python call graphs. The `entrypoint-sync.sh` script drives the synchronization logic inside the sync container, decoupling configuration updates from the proxy's request-serving lifecycle. Because the module has no dependent modules, changes to its internal structure (database schema, API client retry logic, health-check intervals) carry no risk of cascading import breakage, though operational consumers of the proxy endpoint remain sensitive to API contract shifts.

For a complete file inventory and per-file purpose statements within this module, consult the **Codebase Guide** entry for `src/reinvention_ai_integration_hub/services/litellm_service`.

_Domain hint: `LLM proxy / AI gateway infrastructure (multi-tenant LiteLLM deployment with MCP configuration sync)`_

## Responsibility

Packages and operates a self-contained LiteLLM proxy deployment for the integration hub, providing a Dockerized proxy server backed by PostgreSQL with multi-tenant LLM provider access (OpenAI, Anthropic, Vertex AI, Azure OpenAI). It centralizes configuration via environment variables (`Config`), orchestrates services through `docker-compose.yml`, performs health checks against the proxy endpoint, and synchronizes MCP (Model Context Protocol) server definitions from YAML into the LiteLLM database via HTTP API (`sync_mcp_servers_to_db`). Per the graph block, this module is currently isolated — it has no in-repo importers or dependencies and functions as a standalone deployable service consumed operationally rather than via Python imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 10 |
| Public surface | 6 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `Config`
- `sync_mcp_servers_to_db`
- `docker-compose.yml services (postgres, litellm, mcp-sync)`
- `Dockerfile.sync`
- `entrypoint-sync.sh`
- `healthcheck.py`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore` | Defines patterns for files and directories to exclude from Docker build context when creating Doc… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.env.example` | This file serves as a template for environment variable configuration for the LiteLLM proxy servi… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore` | This .gitignore file specifies patterns for files and directories that should be excluded from ve… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/Dockerfile.sync` | Dockerfile for building a container image that synchronizes configuration to a database. It sets… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/README.md` | This README file documents the LiteLLM Proxy Server proof-of-concept, explaining its setup, confi… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/config.py` | This file defines a configuration class that reads and provides access to LiteLLM SDK and Proxy s… | `Config` |
| `src/reinvention_ai_integration_hub/services/litellm_service/docker-compose.yml` | Docker Compose configuration file that orchestrates a multi-container LiteLLM proxy deployment wi… | `postgres`, `litellm`, `mcp-sync`, … (+3) |
| `src/reinvention_ai_integration_hub/services/litellm_service/entrypoint-sync.sh` | Entry point shell script that waits for the LiteLLM server to become healthy before triggering co… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/healthcheck.py` | This file provides HTTP-based health check functionality for the LiteLLM service. It contains uti… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/sync_config_to_db.py` | This file synchronizes MCP (Model Context Protocol) server configurations from a YAML config file… | `sync_mcp_servers_to_db` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/src__reinvention_ai_integration_hub__services__litellm_service.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
