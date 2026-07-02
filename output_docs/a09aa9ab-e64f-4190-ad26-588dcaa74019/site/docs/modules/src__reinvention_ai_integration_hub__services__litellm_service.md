# Module — `src/reinvention_ai_integration_hub/services/litellm_service`

_Domain hint: `AI/LLM proxy infrastructure and model routing (LiteLLM + MCP server configuration management)`_

## Responsibility

Deploys and configures a LiteLLM proxy server as a self-contained, isolated service within the integration hub. It provides multi-tenant AI model routing backed by PostgreSQL, orchestrated via Docker Compose (proxy, database, and a config-sync sidecar). The module exposes a `Config` class for reading LiteLLM SDK/proxy settings from environment variables, a `sync_mcp_servers_to_db` routine that reconciles MCP (Model Context Protocol) server definitions from a YAML file into the LiteLLM database over HTTP, and supporting shell/Python entrypoints (`entrypoint-sync.sh`, `healthcheck.py`) that gate synchronization on proxy health. The graph indicates this module is currently isolated — it is not imported by other Python modules in the repo and does not import from them, so it operates as a standalone deployable service.

## Public surface

- `Config`
- `sync_mcp_servers_to_db`
- `docker-compose.yml (db, litellm, mcp-config-sync services)`
- `Dockerfile.sync`
- `entrypoint-sync.sh`
- `healthcheck.py`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore` | This .dockerignore file specifies patterns for files and directories that should be excluded when… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.env.example` | This is an example environment configuration file for the LiteLLM service. It demonstrates the re… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore` | This is a .gitignore file for the litellm_service directory. It specifies patterns for files and… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/Dockerfile.sync` | Defines a Docker image for synchronizing LiteLLM service configuration to a database. Contains a… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/README.md` | Documentation file explaining the LiteLLM Proxy Server proof-of-concept implementation with multi… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/config.py` | This file provides a centralized configuration class for LiteLLM service settings, loading API ke… | `Config` |
| `src/reinvention_ai_integration_hub/services/litellm_service/docker-compose.yml` | Docker Compose configuration file that orchestrates a multi-container setup for LiteLLM service,… | `db`, `litellm`, `mcp-config-sync` |
| `src/reinvention_ai_integration_hub/services/litellm_service/entrypoint-sync.sh` | Shell script entrypoint that waits for the LiteLLM server to become healthy via curl polling, the… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/healthcheck.py` | Provides a health check mechanism for the LiteLLM service by making HTTP requests to verify servi… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/sync_config_to_db.py` | This file synchronizes MCP (Model Context Protocol) server configurations from a YAML configurati… | `sync_mcp_servers_to_db` |

---

See also: [Modules index](index.md) — every module in this run.
