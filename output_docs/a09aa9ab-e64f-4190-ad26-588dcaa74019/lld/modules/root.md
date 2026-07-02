# Module — `.` (LLD)

The root directory `.` serves as the composition root for the entire Reinvention AI Integration Hub and Journey Builder platform, orchestrating seven external collaborators—`reinvention_ai_integration_hub.app`, `execution_service.app`, Alembic migrations, a Temporal server, PostgreSQL, Redis, and the `itsm-orchestrator-agent`. With zero fan-in and zero fan-out to other modules, this directory sits outside the internal module graph, defining instead how the system bootstraps and how its runtime dependencies wire together. The public surface exposes `start_server.py` and `start_execution_service.py`, each of which implements Temporal health checks (`check_temporal`, `_temporal_address`, `_is_temporal_reachable`) and lifecycle hooks (`startup`, `shutdown`) to ensure the workflow backend is reachable before Uvicorn accepts traffic. Container orchestration artifacts—`Dockerfile`, `entrypoint.sh`, `docker-compose.yml`, and `docker-compose-temporal-local.yml`—package the integration hub, execution service, and all backing stores into a reproducible local environment, while `alembic.ini` and the `alembic (migrations)` collaborator handle schema evolution at container start.

The `/v1/chat/completions` endpoint appears in the public surface because the root-level `openapi.yaml` documents it as the primary API contract for journey execution. Because this directory holds no internal Python modules of its own, it acts purely as the system's composition root: all application logic lives in `reinvention_ai_integration_hub.app` and `execution_service.app`, which the entry-point scripts import and serve. For a file-by-file breakdown of configuration assets, Dockerfiles, and launch scripts in this directory, see the **Codebase Guide** entry for module `.`.

_Domain hint: `AI integration hub / journey builder platform orchestrating chat completions and workflow execution over Temporal`_

## Responsibility

Repository root for the Reinvention AI Integration Hub / Journey Builder API. It houses project-wide configuration (`pyproject.toml`, `requirements.txt`, `alembic.ini`, `project.json`, `.env.example`, `CODEOWNERS`, `.gitignore`), container/orchestration assets (`Dockerfile`, `entrypoint.sh`, `docker-compose.yml`, `docker-compose-temporal-local.yml`), API contract documentation (`openapi.yaml`, `README.md`, `test-chat.html`), and the two Uvicorn entry-point scripts (`start_server.py` for the main integration hub app and `start_execution_service.py` for the execution service). Together these files bootstrap the runtime environment, validate Temporal backend reachability before launch, run Alembic migrations on container start, and define how the Journey Builder API, ITSM orchestrator agent, PostgreSQL, Redis, and Temporal services are composed for local and deployed environments.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 14 symbol(s) |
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
- `/v1/chat/completions`
- `Dockerfile`
- `entrypoint.sh`
- `docker-compose.yml`
- `docker-compose-temporal-local.yml`
- `alembic.ini`
- `pyproject.toml`
- `openapi.yaml`


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
