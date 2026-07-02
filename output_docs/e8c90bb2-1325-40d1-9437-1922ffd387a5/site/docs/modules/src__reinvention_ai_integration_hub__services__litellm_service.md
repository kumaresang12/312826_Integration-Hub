# Module — `src/reinvention_ai_integration_hub/services/litellm_service`

_Domain hint: `Multi-tenant LLM proxy / AI integration gateway infrastructure`_

## Responsibility

Packages and deploys a self-contained LiteLLM proxy server as a multi-tenant LLM gateway. Provides Docker-based orchestration (Postgres + LiteLLM proxy + MCP sync sidecar) via `docker-compose.yml` and `Dockerfile.sync`, exposes a Python `Config` class for SDK/Proxy connector settings driven by environment variables, and includes operational tooling such as `healthcheck.py` for liveness probing and `sync_config_to_db.py` (via `entrypoint-sync.sh`) to reconcile MCP server definitions from YAML into the LiteLLM database. This module is isolated in the dependency graph — it functions as a standalone deployable service rather than an imported Python package.

## Public surface

- `Config`
- `sync_mcp_servers_to_db`
- `docker-compose.yml services (postgres, litellm, mcp-sync)`
- `Dockerfile.sync`
- `entrypoint-sync.sh`

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `src/reinvention_ai_integration_hub/services/litellm_service/.dockerignore` | Specifies files and directories to exclude from the Docker build context for the LiteLLM service,… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.env.example` | Serves as a template for environment configuration for the LiteLLM proxy service, demonstrating r… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/.gitignore` | Defines Git ignore patterns for the litellm_service directory, excluding Python bytecode, virtual… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/Dockerfile.sync` | Dockerfile for building a container image that syncs LiteLLM configuration to a database. Uses Py… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/README.md` | Provides comprehensive documentation for the LiteLLM Proxy Server multi-tenant proof-of-concept,… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/config.py` | This file provides a configuration class for the LiteLLM service that loads and manages settings… | `Config` |
| `src/reinvention_ai_integration_hub/services/litellm_service/docker-compose.yml` | Defines a Docker Compose configuration for orchestrating the LiteLLM service stack, including a P… | `postgres`, `litellm`, `mcp-sync`, … (+3) |
| `src/reinvention_ai_integration_hub/services/litellm_service/entrypoint-sync.sh` | Shell script entrypoint that performs a health check on the LiteLLM server endpoint and then exec… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/healthcheck.py` | This file provides health check functionality for the LiteLLM service, likely containing utilitie… | — |
| `src/reinvention_ai_integration_hub/services/litellm_service/sync_config_to_db.py` | This file provides functionality to synchronize MCP (Model Context Protocol) server configuration… | `sync_mcp_servers_to_db` |

---

See also: [Modules index](index.md) — every module in this run.
