# Module — `.` (LLD)

The repository root serves as the composition root for the entire system, exposing two discrete entry points: `start_server.py` launches the main FastAPI application (from `reinvention_ai_integration_hub.app`) while `start_execution_service.py` starts the Temporal worker process (from `execution_service.app`). Both scripts perform Temporal connectivity checks before handing control to Uvicorn, establishing orchestration as a first-class dependency at boot time. The root also declares the OpenAPI contract (`openapi.yaml`) and the `/v1/chat/completions` endpoint surface, signaling the API's primary capability to external clients.

With zero fan-in and zero fan-out, this module functions strictly as the system boundary—no internal modules import from it, and it imports from application-layer modules rather than exporting abstractions downstream. The collaborator set includes `temporalio` and `event-library` alongside the two application modules, reflecting the platform's reliance on durable workflow orchestration and an external event taxonomy. Packaging metadata (`pyproject.toml`, `requirements.txt`), migration configuration (`alembic.ini`), and containerization manifests (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`) all reside here, making this directory the canonical source for build and deployment contracts.

For the file-level inventory—including `entrypoint.sh`, `.env.example`, and the browser test harness `test-chat.html`—consult the Codebase Guide entry for module `.`, which enumerates the repository-root artifacts in full.

_Domain hint: `Multi-tenant AI chat/integration platform (Journey Builder API) with MCP tool integration and Temporal workflow orchestration`_

## Responsibility

Repository root for the Reinvention AI Integration Hub / Journey Builder API — a multi-tenant FastAPI backend providing chat completion with MCP server integration and Temporal-based workflow orchestration. This directory holds project-level configuration (packaging via `pyproject.toml`/`requirements.txt`, Nx `project.json`, Alembic migration config, environment template `.env.example`), containerization assets (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), the OpenAPI contract (`openapi.yaml`), documentation (`README.md`, `CODEOWNERS`), a browser-based smoke-test UI (`test-chat.html`), and the two service entry points `start_server.py` (main API via `reinvention_ai_integration_hub.app`) and `start_execution_service.py` (execution service via `execution_service.app`), both of which verify Temporal connectivity before launching Uvicorn.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 12 symbol(s) |
| Collaborators | 5 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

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


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
