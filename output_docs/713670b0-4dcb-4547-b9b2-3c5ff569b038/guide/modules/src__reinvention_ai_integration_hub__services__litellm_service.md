# Module — `src/reinvention_ai_integration_hub/services/litellm_service`

_Domain hint: `LLM proxy / AI gateway infrastructure (multi-tenant LiteLLM deployment with MCP configuration sync)`_

## Responsibility

Packages and operates a self-contained LiteLLM proxy deployment for the integration hub, providing a Dockerized proxy server backed by PostgreSQL with multi-tenant LLM provider access (OpenAI, Anthropic, Vertex AI, Azure OpenAI). It centralizes configuration via environment variables (`Config`), orchestrates services through `docker-compose.yml`, performs health checks against the proxy endpoint, and synchronizes MCP (Model Context Protocol) server definitions from YAML into the LiteLLM database via HTTP API (`sync_mcp_servers_to_db`). Per the graph block, this module is currently isolated — it has no in-repo importers or dependencies and functions as a standalone deployable service consumed operationally rather than via Python imports.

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

See also: [Modules index](index.md) — every module in this run.
