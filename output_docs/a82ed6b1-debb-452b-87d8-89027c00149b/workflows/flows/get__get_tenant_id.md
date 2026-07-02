# Sequence flow — `GET` `/get/{tenant_id}`

_Source: `spikes/SHARED-002/services/memory/main.py:34` · Framework: `fastapi` · Handler: `spikes/SHARED-002/services/memory/main.py::get_memory`_

> **No sequence diagram emitted for this route.**

no actionable hops for GET /get/{tenant_id}: all 3 flow step(s) were either render-time noise (decorators, builtins, helpers) or self-calls

A diagram is suppressed when every call edge the upstream extractor found is one of: a render-time *noise* edge (HTTP-verb decorator, Python builtin, FastAPI helper like `Depends`, or common collection method); a *self-edge* inside the same participant lane; or an *unresolved* short-name token. The raw edges are still shown below for audit.

_No resolved cross-file callees were found in the flow either — this handler likely depends entirely on third-party libraries or framework primitives._

## Step-by-step (raw call edges)

Every call edge the static-analysis pass identified for this handler, including ones the diagram suppressed as noise (HTTP-verb decorators, Python builtins, helpers like `Depends`/`Field`, common collection methods, and self-edges). The `Resolved` column tells you whether the callee was matched to a real chunk in this codebase.

| # | Depth | Caller | Callee | Participant | Resolved | Confidence | Source |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `spikes/SHARED-002/services/memory/main.py::get_memory` | `get` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/memory/main.py:34` |
| 2 | 1 | `spikes/SHARED-002/services/memory/main.py::get_memory` | `spikes/SHARED-002/services/memory/main.py::get_memory` | `spikes` | yes | 1.00 | `spikes/SHARED-002/services/memory/main.py:35` |
| 3 | 1 | `spikes/SHARED-002/services/memory/main.py::get_memory` | `get` | `spikes` | no | 0.50 | `spikes/SHARED-002/services/memory/main.py:36` |

---

See also: [API reference](../../api-reference/routes/get__get_tenant_id.md) — request / response schema, parameters, and OpenAPI fragment.
