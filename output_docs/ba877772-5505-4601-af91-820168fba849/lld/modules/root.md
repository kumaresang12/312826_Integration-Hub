# Module — `.` (LLD)

The root directory `.` serves as the **composition root** for the entire system, housing the deployment scaffolding and process-launch harness that binds together the `reinvention_ai_integration_hub.app` FastAPI application, the `execution_service.app` background worker pool, external dependencies on Temporal workflow orchestration, PostgreSQL persistence, and Redis caching. Its public surface consists of twelve artifacts: `start_server.py` and `start_execution_service.py` bootstrap the runtime by verifying Temporal connectivity and invoking uvicorn; `Dockerfile` and the two `docker-compose.yml` variants define the multi-container development and production topologies; `alembic.ini` and the `entrypoint.sh` migration script coordinate schema evolution against PostgreSQL; `pyproject.toml`, `requirements.txt`, and `project.json` declare Python dependencies and project metadata; `.env.example` templates environment variables for tenant isolation and secrets; `openapi.yaml` documents the REST contract.

Because this module declares no internal Python packages and exports zero fan-out to other modules, it exists purely to **launch** rather than provide reusable logic—every runtime concern is delegated to `reinvention_ai_integration_hub.app` or `execution_service.app`. The absence of fan-in indicates that no other module depends on files here, reinforcing its role as the outermost entrypoint rather than a shared library. A reviewer onboarding to the codebase should treat `.` as the single **deployment surface**: changing a Docker image tag, adding an environment variable, or adjusting the uvicorn worker count all happen here, while business logic and API routes live downstream in the application modules.

For the full file inventory and module-internal structure, consult the **Codebase Guide** entry for `.`, which enumerates configuration templates, migration scripts, and launch harnesses in detail.

_Domain hint: `Multi-tenant conversational AI / chat completion backend with workflow orchestration (Journey Builder / ITSM integration hub)`_

## Responsibility

This is the repository root of the Integration Hub / Journey Builder API project — a multi-tenant chat completion backend with AI orchestration capabilities. It provides top-level configuration, containerization, and process-launching scaffolding for the application: environment templates (`.env.example`), build/dependency manifests (`pyproject.toml`, `requirements.txt`, `project.json`), database migration configuration (`alembic.ini`, `entrypoint.sh`), Docker orchestration for the API, PostgreSQL, Temporal workflow engine, Redis cache, and background workers (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`), and Python entrypoint scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch the FastAPI application via uvicorn. It also contains a standalone HTML test harness (`test-chat.html`) for the streaming chat UI.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 12 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
