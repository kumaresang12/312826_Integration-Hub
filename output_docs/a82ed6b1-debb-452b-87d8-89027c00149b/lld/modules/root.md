# Module — `.` (LLD)

The root module `.` serves as the **composition root** for the entire platform, housing the bootstrap scripts `start_server.py` and `start_execution_service.py` that verify Temporal connectivity before launching Uvicorn-hosted FastAPI servers. Its public surface includes deployment artifacts (`Dockerfile`, `docker-compose.yml`, `entrypoint.sh`) and the `/v1/chat/completions` HTTP contract, all of which orchestrate the lifecycle of two application packages: `reinvention_ai_integration_hub.app` and `execution_service.app`. With **zero fan-in and zero fan-out**, this module depends on no peer modules and is depended upon by none—it sits outside the internal module graph, purely responsible for wiring external collaborators (Temporal, PostgreSQL, uvicorn, alembic) into a running system.

The six collaborators listed represent the platform's operational dependencies rather than code-level imports: the two Python application packages it launches, the Alembic migration framework it configures via `alembic.ini`, the Uvicorn ASGI server it invokes, and the Temporal and PostgreSQL services it requires at runtime. Because this directory contains only configuration and entry-point scripts—no importable Python modules—it exhibits no internal coupling to sibling modules. The absence of `dependency_modules` and `dependent_modules` confirms its role as a pure deployment boundary, not a library.

For file-level detail on `start_server.py`, `Dockerfile`, `pyproject.toml`, and the full set of 23 artifacts in this directory, consult the **Codebase Guide** entry for module `.`, which enumerates each configuration file, script, and template alongside its purpose.

_Domain hint: `AI integration hub / workflow orchestration platform providing chat completion APIs and journey/integration automation`_

## Responsibility

Root module of the Reinvention AI Integration Hub (Journey Builder API) — a Python/FastAPI application providing chat completion and workflow orchestration capabilities backed by Temporal, PostgreSQL, Redis, and AWS services. This directory contains top-level bootstrapping and operational artifacts: entry point scripts (`start_server.py`, `start_execution_service.py`) that verify Temporal connectivity and launch Uvicorn servers, container/deployment configuration (`Dockerfile`, `docker-compose.yml`, `docker-compose-temporal-local.yml`, `entrypoint.sh`), Python packaging (`pyproject.toml`, `requirements.txt`), database migration configuration (`alembic.ini`), API contract (`openapi.yaml`), Nx monorepo integration (`project.json`), environment templating (`.env.example`), a browser-based test harness (`test-chat.html`), and repository governance files (`README.md`, `CODEOWNERS`, `.gitignore`). It composes and launches the runtime for underlying application packages such as `reinvention_ai_integration_hub` and `execution_service`.

## At a glance

| Dimension | Value |
|---|---|
| Files | 0 |
| Public surface | 7 symbol(s) |
| Collaborators | 6 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `start_server.py`
- `start_execution_service.py`
- `check_temporal`
- `entrypoint.sh`
- `Dockerfile`
- `docker-compose.yml`
- `/v1/chat/completions`


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/root.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
