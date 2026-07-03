# Sequence flow — `POST` `/v1/agents/cache/invalidate`

_Source: `tests/agent_registry_app.py:349` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::invalidate_cache`_

> **No sequence diagram emitted for this route.**

A diagram is suppressed when every call edge the upstream extractor found is one of: a render-time *noise* edge (HTTP-verb decorator, Python builtin, FastAPI helper like `Depends`, or common collection method); a *self-edge* inside the same participant lane; or an *unresolved* short-name token. The raw edges are still shown below for audit.

_No resolved cross-file callees were found in the flow either — this handler likely depends entirely on third-party libraries or framework primitives._

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::invalidate_cache` | `post` | `tests` | no | 0.50 | `tests/agent_registry_app.py:349` |
| 2 | 1 | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py::invalidate_cache` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:350` |
| 3 | 1 | `tests/agent_registry_app.py::invalidate_cache` | `tests/agent_registry_app.py::invalidate_cache` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:355` |
| 4 | 1 | `tests/agent_registry_app.py::invalidate_cache` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:359` |
| 5 | 1 | `tests/agent_registry_app.py::invalidate_cache` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:360` |

---

See also: [API reference](../../api-reference/routes/post__v1_agents_cache_invalidate.md) — request / response schema, parameters, and OpenAPI fragment.
