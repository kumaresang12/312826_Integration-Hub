# Module — `.` (LLD)

The root module `.` serves as the composition root and deployment boundary for the reinvention-ai-integration-hub platform, exposing two FastAPI process entry points—`start_server.py` for the main chat completions API (`/v1/chat/completions`, `/v1/chat/completions/stream`) and `start_execution_service.py` for the workflow execution service—alongside container orchestration (`docker-compose.yml`, `docker-compose-temporal-local.yml`) and migration scaffolding (`alembic.ini`). Both startup scripts perform Temporal reachability checks (`check_temporal`, `_is_temporal_reachable`) before launching Uvicorn, establishing runtime coupling to the external Temporal cluster; the module also declares collaborators for PostgreSQL, Redis, and downstream agents (ITSM Orchestrator Agent), reflecting its role as the system's side-effect surface and external integration boundary. With zero fan-in and zero fan-out, this module depends on no other internal modules and has no internal dependents, consistent with a composition root that assembles application (`reinvention_ai_integration_hub.app`) and execution (`execution_service.app`) modules into deployable services.

Packaging and deployment artifacts dominate the file list: `pyproject.toml` and `requirements.txt` define the Python package, `Dockerfile` and `entrypoint.sh` containerize both services, `openapi.yaml` documents the public HTTP contract, and `test-chat.html` provides a browser-based streaming smoke test. For a breakdown of which configuration and startup files live here versus which business-logic files live in child modules, consult the **Codebase Guide** entry for module `.`.

_Domain hint: `AI-driven integration/journey orchestration platform (multi-tenant chat completions API with workflow execution via Temporal, backing ITSM and document integrations)`_

## Responsibility

Root of the reinvention-ai-integration-hub repository (aka Journey Builder / Integration Hub API). This module holds project-level configuration, packaging, deployment, and process-entry concerns rather than business logic: Python packaging (`pyproject.toml`, `requirements.txt`), Nx workspace wiring (`project.json`), environment templating (`.env.example`), database migration config (`alembic.ini`), container and multi-service orchestration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), the public API contract (`openapi.yaml`), code ownership (`CODEOWNERS`), documentation (`README.md`), a browser-based streaming smoke-test page (`test-chat.html`), and two runtime entry points — `start_server.py` for the main FastAPI Integration Hub app and `start_execution_service.py` for the workflow execution service — both of which perform Temporal reachability checks before launching Uvicorn.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 15 symbol(s) |
| Collaborators | 8 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
