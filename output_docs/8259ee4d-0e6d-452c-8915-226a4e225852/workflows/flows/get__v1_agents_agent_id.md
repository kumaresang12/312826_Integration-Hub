# Sequence flow — `GET` `/v1/agents/{agent_id}`

_Source: `tests/agent_registry_app.py:162` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::get_agent_by_id`_

> **No sequence diagram emitted for this route.**

A diagram is suppressed when every call edge the upstream extractor found is one of: a render-time *noise* edge (HTTP-verb decorator, Python builtin, FastAPI helper like `Depends`, or common collection method); a *self-edge* inside the same participant lane; or an *unresolved* short-name token. The raw edges are still shown below for audit.

_No resolved cross-file callees were found in the flow either — this handler likely depends entirely on third-party libraries or framework primitives._

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::get_agent_by_id` | `get` | `tests` | no | 0.50 | `tests/agent_registry_app.py:162` |
| 2 | 1 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:163` |
| 3 | 1 | `tests/agent_registry_app.py::get_agent_by_id` | `tests/agent_registry_app.py::get_agent_by_id` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:171` |
| 4 | 1 | `tests/agent_registry_app.py::get_agent_by_id` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:174` |
| 5 | 1 | `tests/agent_registry_app.py::get_agent_by_id` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:181` |
| 6 | 1 | `tests/agent_registry_app.py::get_agent_by_id` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:182` |

---

See also: [API reference](../../api-reference/routes/get__v1_agents_agent_id.md) — request / response schema, parameters, and OpenAPI fragment.
