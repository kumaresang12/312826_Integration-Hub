# Healthchecks — code-analyser-repo-xfdt854j

**5 healthcheck routes** detected by path convention (`/health`, `/healthz`, `/ready`, `/livez`, `/status`, `/ping`, plus the `api/<healthcheck>` / `_internal/<healthcheck>` variants).

The `Auth` column flags routes that REQUIRE authentication — an anti-pattern for orchestrator probes, which typically can't carry credentials. If a healthcheck requires auth, the platform usually needs a separate `/_internal/health` route mounted without auth.

| Method | Path | Handler | Framework | Auth |
|---|---|---|---|---|
| `GET` | [`/health`](../reference/routes/get__health.md) | `spikes/HUB-002/rest-api/server.py::health_check` | fastapi | _unknown_ |
| `GET` | [`/health`](../reference/routes/get__health.md) | `spikes/SHARED-002/services/hub/main.py::health` | fastapi | _unknown_ |
| `GET` | [`/health`](../reference/routes/get__health.md) | `spikes/SHARED-002/services/memory/main.py::health` | fastapi | _unknown_ |
| `GET` | [`/health`](../reference/routes/get__health.md) | `src/reinvention_ai_integration_hub/routers/health.py::health_check` | fastapi | _unknown_ |
| `GET` | [`/health`](../reference/routes/get__health.md) | `tests/agent_registry_app.py::health_check` | fastapi | _unknown_ |

