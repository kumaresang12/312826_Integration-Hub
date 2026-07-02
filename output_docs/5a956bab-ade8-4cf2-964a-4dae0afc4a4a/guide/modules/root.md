# Module — `.`

_Domain hint: `Multi-tenant conversational AI / chat completion backend with workflow orchestration (Journey Builder / ITSM integration hub)`_

## Responsibility

This is the repository root of the Integration Hub / Journey Builder API project — a multi-tenant chat completion backend with AI orchestration capabilities. It provides top-level configuration, containerization, and process-launching scaffolding for the application: environment templates (`.env.example`), build/dependency manifests (`pyproject.toml`, `requirements.txt`, `project.json`), database migration configuration (`alembic.ini`, `entrypoint.sh`), Docker orchestration for the API, PostgreSQL, Temporal workflow engine, Redis cache, and background workers (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`), and Python entrypoint scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch the FastAPI application via uvicorn. It also contains a standalone HTML test harness (`test-chat.html`) for the streaming chat UI.

## Public surface

- `start_server.py`
- `start_execution_service.py`
- `entrypoint.sh`
- `Dockerfile`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `openapi.yaml`
- `alembic.ini`
- `pyproject.toml`
- `requirements.txt`
- `project.json`
- `.env.example`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic (migrations)`
- `Temporal`
- `PostgreSQL`
- `Redis`

---

See also: [Modules index](index.md) — every module in this run.
