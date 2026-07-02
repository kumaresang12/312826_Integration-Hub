# Module — `.`

_Domain hint: `AI integration hub / journey builder platform orchestrating chat completions and workflow execution over Temporal`_

## Responsibility

Repository root for the Reinvention AI Integration Hub / Journey Builder API. It houses project-wide configuration (`pyproject.toml`, `requirements.txt`, `alembic.ini`, `project.json`, `.env.example`, `CODEOWNERS`, `.gitignore`), container/orchestration assets (`Dockerfile`, `entrypoint.sh`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`, `test-chat.html`), and the two Uvicorn entry-point scripts (`start_server.py` for the main integration hub app and `start_execution_service.py` for the execution service). Together these files bootstrap the runtime environment, validate Temporal backend reachability before launch, run Alembic migrations on container start, and define how the Journey Builder API, ITSM orchestrator agent, PostgreSQL, Redis, and Temporal services are composed for local and deployed environments.

## Public surface

- `start_server.py:check_temporal`
- `start_server.py:_temporal_address`
- `start_server.py:_is_temporal_reachable`
- `start_execution_service.py:check_temporal`
- `start_execution_service.py:startup`
- `start_execution_service.py:shutdown`
- `/v1/chat/completions`
- `Dockerfile`
- `entrypoint.sh`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `alembic.ini`
- `pyproject.toml`
- `openapi.yaml`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic (migrations)`
- `Temporal server`
- `PostgreSQL`
- `Redis`
- `itsm-orchestrator-agent`

---

See also: [Modules index](index.md) — every module in this run.
