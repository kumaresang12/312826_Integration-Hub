# Module — `.`

_Domain hint: `AI Integration Hub / Journey Builder — orchestration platform for chat completions and workflow execution (Temporal-based) in an ITSM / enterprise automation domain`_

## Responsibility

Root project directory for the Reinvention AI Integration Hub / Journey Builder API. It holds top-level configuration (`pyproject.toml`, `requirements.txt`, `alembic.ini`, `.env.example`, `project.json`), container and orchestration definitions (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), API contract documentation (`openapi.yaml`, `README.md`), a manual chat testing harness (`test-chat.html`), and the two Python entry-point scripts `start_server.py` and `start_execution_service.py` which bootstrap the main FastAPI app and the Temporal-backed execution service respectively (validating Temporal reachability, loading `.env`, configuring CORS, and launching uvicorn). Together these files define how the application is packaged, configured, migrated (via Alembic), containerized, and started in local/dev/prod environments.

## Public surface

- `start_server.py:check_temporal`
- `start_server.py:_temporal_address`
- `start_server.py:_is_temporal_reachable`
- `start_execution_service.py:check_temporal`
- `start_execution_service.py:startup`
- `start_execution_service.py:shutdown`
- `start_execution_service.py:app`
- `Dockerfile`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `entrypoint.sh`
- `alembic.ini`
- `openapi.yaml`
- `.env.example`
- `pyproject.toml`
- `requirements.txt`
- `project.json`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic (migrations)`
- `Temporal server`
- `PostgreSQL`
- `Redis`
- `ITSM Orchestrator Agent`

---

See also: [Modules index](index.md) — every module in this run.
