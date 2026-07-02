# Module — `.`

_Domain hint: `Multi-tenant AI chat/integration platform (Journey Builder API) with MCP tool integration and Temporal workflow orchestration`_

## Responsibility

Repository root for the Reinvention AI Integration Hub / Journey Builder API — a multi-tenant FastAPI backend providing chat completion with MCP server integration and Temporal-based workflow orchestration. This directory holds project-level configuration (packaging via `pyproject.toml`/`requirements.txt`, Nx `project.json`, Alembic migration config, environment template `.env.example`), containerization assets (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), the OpenAPI contract (`openapi.yaml`), documentation (`README.md`, `CODEOWNERS`), a browser-based smoke-test UI (`test-chat.html`), and the two service entry points `start_server.py` (main API via `reinvention_ai_integration_hub.app`) and `start_execution_service.py` (execution service via `execution_service.app`), both of which verify Temporal connectivity before launching Uvicorn.

## Public surface

- `start_server.py`
- `start_execution_service.py`
- `Dockerfile`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `entrypoint.sh`
- `alembic.ini`
- `pyproject.toml`
- `requirements.txt`
- `openapi.yaml`
- `.env.example`
- `/v1/chat/completions`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic`
- `temporalio`
- `event-library`

---

See also: [Modules index](index.md) — every module in this run.
