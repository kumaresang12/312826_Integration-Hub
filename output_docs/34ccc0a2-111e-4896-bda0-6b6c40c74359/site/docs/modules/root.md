# Module — `.`

_Domain hint: `Enterprise AI integration and workflow orchestration platform (multi-tenant chat completions with Temporal-backed execution)`_

## Responsibility

This is the repository root of the `reinvention-ai-integration-hub` project, an enterprise integration platform for AI workflows. It provides top-level project configuration (Python packaging via `pyproject.toml` and `requirements.txt`, Nx workspace via `project.json`, Alembic migrations via `alembic.ini`), containerization assets (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), environment templates (`.env.example`), API contract documentation (`openapi.yaml`, `README.md`), and runtime entry points (`start_server.py` for the main AI Integration Hub FastAPI app and `start_execution_service.py` for the execution service). The entry points bootstrap Uvicorn, verify Temporal backend reachability, configure CORS, and wire up startup/shutdown handlers for the underlying application packages.

## Public surface

- `start_server.py:check_temporal`
- `start_server.py:_temporal_address`
- `start_server.py:_is_temporal_reachable`
- `start_execution_service.py:check_temporal`
- `start_execution_service.py:startup`
- `start_execution_service.py:shutdown`
- `/v1/chat/completions`
- `/v1/chat/completions/stream`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `auth`
- `alembic (migrations)`
- `Temporal server`
- `PostgreSQL`
- `Redis`
- `Uvicorn/FastAPI`

---

See also: [Modules index](index.md) — every module in this run.
