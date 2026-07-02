# Module — `.` (LLD)

The root directory assembles configuration, deployment, and bootstrap concerns that span the entire AI Integration Hub / Journey Builder platform. It exposes two entry-point scripts—`start_server.py` and `start_execution_service.py`—which validate Temporal connectivity via `check_temporal` and `_is_temporal_reachable` before launching the main FastAPI application and the Temporal worker service respectively. The public surface also includes container orchestration files (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`) and the Alembic migration configuration (`alembic.ini`), binding the repository to PostgreSQL, Redis, the Temporal server, and the ITSM Orchestrator Agent as collaborators.

Because this module shows zero fan-in and zero fan-out, it occupies the composition root of the system: no other module depends on it, and it formally depends on no sibling module (though it imports and starts `reinvention_ai_integration_hub.app` and `execution_service.app` at runtime). The dual entry points partition responsibilities cleanly—one for the HTTP API surface, one for asynchronous workflow execution—yet both share the same environment-loading and Temporal health-check logic, suggesting opportunity for a shared bootstrap utility if those scripts grow further.

For a file-by-file breakdown of configuration assets, packaging metadata, and the remaining scaffolding in this directory, consult the Codebase Guide entry for module `.`.

_Domain hint: `AI Integration Hub / Journey Builder — orchestration platform for chat completions and workflow execution (Temporal-based) in an ITSM / enterprise automation domain`_

## Responsibility

Root project directory for the Reinvention AI Integration Hub / Journey Builder API. It holds top-level configuration (`pyproject.toml`, `requirements.txt`, `alembic.ini`, `.env.example`, `project.json`), container and orchestration definitions (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), API contract documentation (`openapi.yaml`, `README.md`), a manual chat testing harness (`test-chat.html`), and the two Python entry-point scripts `start_server.py` and `start_execution_service.py` which bootstrap the main FastAPI app and the Temporal-backed execution service respectively (validating Temporal reachability, loading `.env`, configuring CORS, and launching uvicorn). Together these files define how the application is packaged, configured, migrated (via Alembic), containerized, and started in local/dev/prod environments.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 17 symbol(s) |
| Collaborators | 7 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
