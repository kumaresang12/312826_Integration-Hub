# Module — `.` (LLD)

The root directory `.` serves as the composition root for the entire `reinvention-ai-integration-hub` platform, orchestrating two FastAPI applications—`reinvention_ai_integration_hub.app` and `execution_service.app`—alongside dependencies on Temporal, PostgreSQL, Redis, and an `auth` module. Its public surface consists exclusively of entry-point logic: `start_server.py` and `start_execution_service.py` expose `check_temporal`, `startup`, and `shutdown` hooks, while the runtime mounts `/v1/chat/completions` and `/v1/chat/completions/stream` endpoints for multi-tenant AI operations. Both entry points perform identical Temporal reachability checks via `_temporal_address` and `_is_temporal_reachable`, ensuring the workflow backend is available before Uvicorn begins serving traffic. With zero fan-in and zero fan-out at the module level, this directory functions purely as a bootstrap layer—dependency resolution, environment loading, and CORS configuration happen here, but no application logic leaks upward.

Because the root owns containerization (`Dockerfile`, `docker-compose.yml`), migrations (`alembic.ini`), and packaging metadata (`pyproject.toml`), any change to deployment topology, database schema versioning, or Python dependency constraints will touch files in this directory. The side-effect surface is substantial: startup handlers initialize database pools, Temporal workers, and Redis connections, while shutdown handlers drain in-flight requests and close resources. For a detailed inventory of configuration files, lock files, and orchestration scripts residing at this level, consult the **Codebase Guide** entry for module `.`.

_Domain hint: `Enterprise AI integration and workflow orchestration platform (multi-tenant chat completions with Temporal-backed execution)`_

## Responsibility

This is the repository root of the `reinvention-ai-integration-hub` project, an enterprise integration platform for AI workflows. It provides top-level project configuration (Python packaging via `pyproject.toml` and `requirements.txt`, Nx workspace via `project.json`, Alembic migrations via `alembic.ini`), containerization assets (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), environment templates (`.env.example`), API contract documentation (`openapi.yaml`, `README.md`), and runtime entry points (`start_server.py` for the main AI Integration Hub FastAPI app and `start_execution_service.py` for the execution service). The entry points bootstrap Uvicorn, verify Temporal backend reachability, configure CORS, and wire up startup/shutdown handlers for the underlying application packages.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 8 symbol(s) |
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


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
