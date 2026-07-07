# Module — `.`

_Domain hint: `AI-driven integration/journey orchestration platform (multi-tenant chat completions API with workflow execution via Temporal, backing ITSM and document integrations)`_

## Responsibility

Root of the reinvention-ai-integration-hub repository (aka Journey Builder / Integration Hub API). This module holds project-level configuration, packaging, deployment, and process-entry concerns rather than business logic: Python packaging (`pyproject.toml`, `requirements.txt`), Nx workspace wiring (`project.json`), environment templating (`.env.example`), database migration config (`alembic.ini`), container and multi-service orchestration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), the public API contract (`openapi.yaml`), code ownership (`CODEOWNERS`), documentation (`README.md`), a browser-based streaming smoke-test page (`test-chat.html`), and two runtime entry points — `start_server.py` for the main FastAPI Integration Hub app and `start_execution_service.py` for the workflow execution service — both of which perform Temporal reachability checks before launching Uvicorn.

## Public surface

- `start_server.py:check_temporal`
- `start_server.py:_temporal_address`
- `start_server.py:_is_temporal_reachable`
- `start_execution_service.py:check_temporal`
- `start_execution_service.py:startup`
- `start_execution_service.py:shutdown`
- `/v1/chat/completions`
- `/v1/chat/completions/stream`
- `reinvention-ai-integration-hub (package)`
- `Dockerfile`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `entrypoint.sh`
- `alembic.ini`
- `.env.example`

## Collaborators

- `reinvention_ai_integration_hub.app`
- `execution_service.app`
- `alembic`
- `uvicorn`
- `Temporal`
- `PostgreSQL`
- `Redis`
- `ITSM Orchestrator Agent`

---

See also: [Modules index](index.md) — every module in this run.
