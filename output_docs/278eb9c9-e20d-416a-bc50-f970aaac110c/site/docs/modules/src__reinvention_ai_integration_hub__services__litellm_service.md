# Module — `src/reinvention_ai_integration_hub/services/litellm_service`

_Domain hint: `LLM proxy / AI model gateway infrastructure`_

## Responsibility

Deploys and configures a self-contained LiteLLM proxy service that provides a unified interface to multiple LLM providers. This module bundles Docker Compose orchestration (PostgreSQL database, LiteLLM proxy server, and a config-sync sidecar), a Python `Config` class for exposing SDK/Proxy connector settings from environment variables, and a `sync_mcp_servers_to_db` script that reconciles MCP (Model Context Protocol) server definitions from `config.yaml` into the LiteLLM database. It also includes a healthcheck script and a shell entrypoint that waits for the proxy to be ready before running the sync. The graph indicates this module is currently isolated (no in-repo importers or dependencies), operating as a standalone deployable service.

## Public surface

- `Config`
- `Config.get_sdk_config`
- `Config.get_proxy_config`
- `sync_mcp_servers_to_db`
- `docker-compose.yml`
- `Dockerfile.sync`
- `entrypoint-sync.sh`
- `healthcheck.py`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore` | This .dockerignore file specifies patterns for files and directories that should be excluded from… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.env.example` | Provides an example environment variable configuration template for the LiteLLM service, demonstr… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore` | This .gitignore file specifies which files and directories should be excluded from Git version co… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/Dockerfile.sync` | Defines a Docker image for synchronizing configuration to a database in the litellm service. This… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/README.md` | This README provides comprehensive documentation for the LiteLLM Proxy Server proof of concept, d… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/config.py` | This file defines a Config class that manages environment-based configuration settings for LiteLL… | `Config`, `Config.get_sdk_config`, `Config.get_proxy_config` |
| `src/reinvention_ai_integration_hub/services/litellm_service/docker-compose.yml` | Docker Compose configuration file that orchestrates a multi-container setup for the LiteLLM servi… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/entrypoint-sync.sh` | Shell script entrypoint that waits for the LiteLLM server to become ready by polling its health e… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/healthcheck.py` | This file provides health check functionality for the LiteLLM service by making HTTP requests to… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/sync_config_to_db.py` | This file synchronizes MCP (Model Context Protocol) server configurations from a local config.yam… | `sync_mcp_servers_to_db` |

---

See also: [Modules index](index.md) — every module in this run.
