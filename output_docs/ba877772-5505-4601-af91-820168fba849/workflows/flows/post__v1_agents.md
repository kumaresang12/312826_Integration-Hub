# Sequence flow — `POST` `/v1/agents`

_Source: `tests/agent_registry_app.py:219` · Framework: `fastapi` · Handler: `tests/agent_registry_app.py::create_agent`_

> **No sequence diagram emitted for this route.**

no actionable hops for POST /v1/agents: all 6 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls

A diagram is suppressed when every call edge the upstream extractor found is one of: a render-time *noise* edge (HTTP-verb decorator, Python builtin, FastAPI helper like `Depends`, or common collection method); a *self-edge* inside the same participant lane; or an *unresolved* short-name token. The raw edges are still shown below for audit.

_No resolved cross-file callees were found in the flow either — this handler likely depends entirely on third-party libraries or framework primitives._

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `tests/agent_registry_app.py::create_agent` | `post` | `tests` | no | 0.50 | `tests/agent_registry_app.py:219` |
| 2 | 1 | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py::create_agent` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:220` |
| 3 | 1 | `tests/agent_registry_app.py::create_agent` | `tests/agent_registry_app.py::create_agent` | `tests` | yes | 1.00 | `tests/agent_registry_app.py:227` |
| 4 | 1 | `tests/agent_registry_app.py::create_agent` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:232` |
| 5 | 1 | `tests/agent_registry_app.py::create_agent` | `error` | `tests` | no | 0.50 | `tests/agent_registry_app.py:237` |
| 6 | 1 | `tests/agent_registry_app.py::create_agent` | `HTTPException` | `tests` | no | 0.50 | `tests/agent_registry_app.py:238` |

---

See also: [API reference](../../api-reference/routes/post__v1_agents.md) — request / response schema, parameters, and OpenAPI fragment.
