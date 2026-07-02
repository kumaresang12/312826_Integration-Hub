# `GET` `/models`

_Source: `src/reinvention_ai_integration_hub/routers/models.py:22` · Framework: `fastapi` · Handler: `src/reinvention_ai_integration_hub/routers/models.py::list_models`_

**Return the list of models available to this tenant.**

Priority: tenant config allowlist → LiteLLM proxy.

**Tags:** `models`

## Parameters

| Name | In | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `tenant_id` | `header` | `str` | yes | `Header(...` | — |

## Responses

| Status | Type | Description |
|---|---|---|
| `200` | — | Successful response |
| `404` | — | Not found |
| `502` | — | HTTP 502 |

## Raised exceptions
- `HTTPException(404)`
- `HTTPException(502)`

---

See also: [Sequence flow](../../flows/get__models.md) — call-graph walk from this handler with participant attribution.
