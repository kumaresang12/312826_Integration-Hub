# Module — `.`

_Domain hint: `AI integration hub / workflow orchestration platform providing chat completion APIs and journey/integration automation`_

## Responsibility

Root module of the Reinvention AI Integration Hub (Journey Builder API) — a Python/FastAPI application providing chat completion and workflow orchestration capabilities backed by Temporal, PostgreSQL, Redis, and AWS services. This directory contains top-level bootstrapping and operational artifacts: entry point scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch Uvicorn servers, container/deployment configuration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), Python packaging (`pyproject.toml`, `requirements.txt`), database migration configuration (`alembic.ini`), API contract (`openapi.yaml`), Nx monorepo integration (`project.json`), environment templating (`.env.example`), a browser-based test harness (`test-chat.html`), and repository governance files (`README.md`, `CODEOWNERS`, `.gitignore`). It composes and launches the runtime for underlying application packages such as `reinvention_ai_integration_hub` and `execution_service`.

## Public surface

- `start_server.py`
- `start_execution_service.py`
- `check_temporal`
- `entrypoint.sh`
- `Dockerfile`
- `docker-compose.yml`
- `/v1/chat/completions`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic`
- `uvicorn`
- `Temporal`
- `PostgreSQL`

---

See also: [Modules index](index.md) — every module in this run.
