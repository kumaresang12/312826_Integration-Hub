# Module — `src/reinvention_ai_integration_hub/services/litellm_service`

_Domain hint: `LLM proxy infrastructure / multi-tenant AI gateway`_

## Responsibility

Self-contained deployment module that packages and configures a LiteLLM proxy server for multi-tenant LLM routing across 30+ providers (OpenAI, Anthropic, Gemini, Groq). It provides Docker-based orchestration (via `docker-compose.yml` and `Dockerfile.sync`) composing a PostgreSQL backend, the LiteLLM proxy, and an MCP config sync sidecar. The module handles configuration loading (`Config`), health checks (`healthcheck.py`), and synchronization of MCP server definitions from a YAML file into the LiteLLM database (`sync_mcp_servers_to_db`). The module is isolated (no in-repo imports or importers), operating as a standalone infrastructure/proxy service.

## Public surface

- `Config`
- `sync_mcp_servers_to_db`
- `healthcheck.py`
- `docker-compose.yml`
- `Dockerfile.sync`
- `entrypoint-sync.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore` | This .dockerignore file specifies patterns for files and directories that should be excluded when… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.env.example` | This file serves as a template for environment variable configuration for the LiteLLM proxy servi… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore` | Specifies patterns for Git to ignore files and directories in the litellm_service, such as build… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/Dockerfile.sync` | Defines a Docker image for a synchronization service that syncs LiteLLM configuration to a databa… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/README.md` | Documentation file for the LiteLLM Proxy Server multi-tenant proof-of-concept, covering setup, co… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/config.py` | This file defines the Config class which manages configuration settings for the LiteLLM service,… | `Config` |
| `src/reinvention_ai_integration_hub/services/litellm_service/docker-compose.yml` | Docker Compose configuration file that orchestrates a LiteLLM proxy service deployment with Postg… | `postgres:5434`, `litellm:4000`, `mcp-sync` |
| `src/reinvention_ai_integration_hub/services/litellm_service/entrypoint-sync.sh` | Shell script entrypoint that performs health check polling on the LiteLLM server and then execute… | `entrypoint-sync.sh` |
| `src/reinvention_ai_integration_hub/services/litellm_service/healthcheck.py` | This file provides health check functionality for the LiteLLM service, likely using HTTP requests… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/sync_config_to_db.py` | This file synchronizes MCP (Model Context Protocol) server configurations from a YAML config file… | `sync_mcp_servers_to_db` |

---

See also: [Modules index](index.md) — every module in this run.
