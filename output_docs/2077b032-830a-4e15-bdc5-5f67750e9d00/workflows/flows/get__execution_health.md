# Sequence flow — `GET` `/execution/health`

_Source: `src/execution_service/routers/health.py:10` · Framework: `fastapi` · Handler: `src/execution_service/routers/health.py::health_check`_

> **No sequence diagram emitted for this route.**

A diagram is suppressed when every call edge the upstream extractor found is one of: a render-time *noise* edge (HTTP-verb decorator, Python builtin, FastAPI helper like `Depends`, or common collection method); a *self-edge* inside the same participant lane; or an *unresolved* short-name token. The raw edges are still shown below for audit.

### Resolved internal callees

These resolved cross-file callees were found but did not produce a rendered hop (they collapsed into the handler's own lane). Follow them in the source for the actual control flow:

- `tests/agent_registry_app.py::health_check` — `tests/agent_registry_app.py`

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `src/execution_service/routers/health.py::health_check` | `get` | `src` | no | 0.50 | `src/execution_service/routers/health.py:10` |
| 2 | 1 | `src/execution_service/routers/health.py::health_check` | `tests/agent_registry_app.py::health_check` | `src` | yes | 1.00 | `src/execution_service/routers/health.py:11` |
| 3 | 1 | `src/execution_service/routers/health.py::health_check` | `Depends` | `src` | no | 0.50 | `src/execution_service/routers/health.py:11` |
| 4 | 2 | `tests/agent_registry_app.py::health_check` | `tests/agent_registry_app.py::health_check` | `tests` | yes | 0.85 | `tests/agent_registry_app.py:119` |

---

See also: [API reference](../../api-reference/routes/get__execution_health.md) — request / response schema, parameters, and OpenAPI fragment.
